from __future__ import annotations

import ast
import re
from collections.abc import Callable, Iterator
from urllib.parse import parse_qsl, urlsplit

from .names import Names, unwrapped
from .rules import ANY_DRIVER, BY_TARGET, DRIVERS, ENGINES, URLLIB3_POOLS, Rule

Finding = tuple[int, int, str]
DSN = re.compile(r"(\w+)\s*=\s*('(?:[^'\\]|\\.)*'|\S*)")  # libpq "key=value key='value'"


# these do not wait for the server until they are used, so a timeout can still be set after the call
SET_LATER = ("socket.create_connection", "http.client.HTTPConnection", "http.client.HTTPSConnection", "httplib2.Http")

VALUE = "\0"  # stands for the {...} parts of an f-string


def _literal(expr: ast.expr) -> object:
    """The value of a literal, or ... if it is not one."""
    try:
        return ast.literal_eval(expr)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return ...


def _no_limit(value: object, rule: Rule) -> bool:
    """True for a 0 that the library reads as "wait forever"."""
    if not rule.zero_is_forever or not isinstance(value, (int, float, str)):
        return False
    try:
        return float(value) <= 0
    except (ValueError, OverflowError):
        return False


def _url(call: ast.Call, rule: Rule) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg in rule.url_args:
            return kw.value
    if rule.url_position is not None and len(call.args) > rule.url_position:
        return call.args[rule.url_position]
    return None


def _text(expr: ast.expr | None) -> str | None:
    """A string, or an f-string with a VALUE for each part we do not know."""
    if isinstance(expr, ast.JoinedStr):
        return "".join(_text(part) if isinstance(part, ast.Constant) else VALUE for part in expr.values)
    return expr.value if isinstance(expr, ast.Constant) and isinstance(expr.value, str) else None


def _hides_options(url: str) -> bool:
    """True if a VALUE in this URL may hold more than a host, a port or a name."""
    if VALUE not in url:
        return False
    scheme, _, rest = url.partition("://")
    address, _, query = rest.partition("?")
    if query:
        return any(VALUE in pair.partition("=")[0] for pair in query.split("&"))
    # f"redis://{host}:{port}" is clear, f"redis://{address}" and f"{base}/{path}{options}" are not
    end = re.split(r"[/:]", address)
    return VALUE in scheme or len(end) == 1 or end[-1].count(VALUE) > 1


def _start(expr: ast.expr | None) -> str:
    """The text that "text" + x, "text%s" % x and "text{}".format(x) start with."""
    if isinstance(expr, ast.BinOp):
        return _start(expr.left)
    if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute):
        return "file:" if expr.func.attr == "as_uri" else _start(expr.func.value)  # as_uri() is from pathlib
    return _text(expr) or ""


def _url_state(expr: ast.expr, rule: Rule) -> str:
    """"set", "missing", "no limit", or "unknown" if we cannot tell."""
    if isinstance(expr, (ast.List, ast.Tuple)):  # pymongo takes a list of hosts
        states = {_url_state(item, rule) for item in expr.elts}
        return next((s for s in ("set", "unknown", "no limit") if s in states), "missing")
    text = _text(expr)
    if text is None:
        return "unknown"
    if "://" in text:
        try:
            pairs = parse_qsl(urlsplit(text).query, keep_blank_values=True)
        except ValueError:  # malformed URL
            return "unknown"
    elif VALUE in text:
        return "unknown"
    else:
        pairs = [(k, v.strip("'")) for k, v in DSN.findall(text)]
    wanted = {k.lower() for k in rule.any_of}
    given = [v for k, v in pairs if k.lower() in wanted]
    if rule.skip_if & {k for k, _ in pairs}:
        return "set"
    if not given:
        return "unknown" if _hides_options(text) else "missing"
    return "no limit" if all(_no_limit(v, rule) for v in given) else "set"


def _at_least(version: tuple[int, ...], wanted: tuple[int, ...]) -> bool:
    """Compare release tuples so that (8,) equals (8, 0)."""
    size = max(len(version), len(wanted))
    return version + (0,) * (size - len(version)) >= wanted + (0,) * (size - len(wanted))


def _nested(call: ast.Call, kws: dict, rule: Rule) -> ast.expr | None:
    """The options dict that the library uses instead of the plain keywords."""
    if rule.nested is None:
        return None
    name, position = rule.nested
    expr = kws.get(name) or (call.args[position] if position is not None and len(call.args) > position else None)
    return None if expr is None or _literal(expr) is None else expr


def _driver(call: ast.Call) -> Rule | None:
    """The rule for the database driver that a SQLAlchemy URL names."""
    text = _text(_url(call, ANY_DRIVER))
    if text is None or VALUE in text.partition("://")[0]:
        return ANY_DRIVER if _url(call, ANY_DRIVER) else None
    return DRIVERS.get(text.partition("://")[0])


def _check_connect(call: ast.Call, name: str, rule: Rule, maker: ast.Call) -> str | None:
    """FTP().connect("h"): the timeout can be in either call, but SMTP takes it only in the first."""
    ftp = name.startswith("ftplib.")
    given = [kw.value for c in (call, maker) for kw in c.keywords if kw.arg == "timeout"]
    given += call.args[2:3] if ftp else []
    unclear = any(kw.arg is None for c in (call, maker) for kw in c.keywords)
    if unclear or maker.args or any(isinstance(a, ast.Starred) for a in call.args):
        return None
    if any(kw.arg == "host" for kw in maker.keywords):  # connected already, and checked there
        return None
    if any(_literal(value) is not None for value in given):
        return None
    fix = rule.hint if ftp else f"{name.removesuffix('.connect')}({rule.hint})"
    if given:
        return f"TMO901 {name}: timeout explicitly disabled with None (for example, use {fix})"
    return f"{rule.code} {rule.message.format(call=name)} (for example, {'add' if ftp else 'use'} {fix})"


def _check_call(call: ast.Call, name: str, rule: Rule, lowest: Callable) -> str | None:
    kws = {k.arg: k.value for k in call.keywords}
    if None in kws or any(isinstance(a, ast.Starred) for a in call.args):
        return None
    if name in rule.lazy and not call.args and "host" not in kws:
        return None
    if rule.skip_if & kws.keys():
        return None
    if name.startswith("urllib.request."):
        url = call.args[0] if call.args else kws.get("url", kws.get("fullurl"))
        if _start(url).startswith(("file:", "data:")):
            return None  # no network
    message, hint = rule.message.format(call=name), rule.hint
    nested = _nested(call, kws, rule)
    if nested is not None:
        if not isinstance(nested, ast.Dict) or not all(isinstance(k, ast.Constant) for k in nested.keys):
            return None
        kws = {k.value: v for k, v in zip(nested.keys, nested.values)}
        message, hint = rule.nested_message.format(call=name), rule.nested_hint
        if rule.skip_if & kws.keys():
            return None
    wanted = {k.lower() for k in rule.any_of}  # pymongo takes sockettimeoutms too
    given = [v for k, v in kws.items() if str(k).lower() in wanted]
    given += [call.args[i] for t, i in rule.positional if t == name and len(call.args) > i]
    state = "missing"
    if given:
        values = [_literal(v) for v in given]
        if all(v is None for v in values):
            return f"TMO901 {name}: timeout explicitly disabled with None (for example, use {hint})"
        if not all(v is None or _no_limit(v, rule) for v in values):
            return None
        state = "no limit"
    elif (url := _url(call, rule)) is not None:
        state = _url_state(url, rule)
        if state == "set":
            return None
        if state == "unknown" or rule is ANY_DRIVER:  # we do not know which setting the driver needs
            return f"TMO902 {name}: no timeout here, and the URL cannot be checked (for example, add {hint})"
    if rule.fixed_in:
        low = lowest(rule.fixed_in[0])
        # unknown: a fresh install gets the fixed version
        if low is None or _at_least(low, rule.fixed_in[1]):
            return None
    if state == "no limit":
        return (
            f"{rule.code} {name}: a timeout of 0 means no limit here, so it can block forever "
            f"(for example, use {hint})"
        )
    return f"{rule.code} {message} (for example, add {hint})"


def _covered(tree: ast.AST, calls: list[tuple[ast.Call, str, list[ast.Call]]]) -> set[str]:
    """Codes and names that something else in this file already gives a timeout, or may give one."""
    def has(call: ast.Call, keyword: str) -> bool:
        return any(kw.arg in (keyword, None) for kw in call.keywords)

    out: set[str] = set()
    defaults = {
        "socket.setdefaulttimeout": {"TMO402", "TMO403", "TMO501"},
        "websocket.setdefaulttimeout": {"TMO404"},
    }
    for call, name, _ in calls:
        if name in defaults and call.args and _literal(call.args[0]) is not None:
            out |= defaults[name]
    servers = [call for call, name, _ in calls if name in ("ldap3.Server", "ldap3.core.server.Server")]
    # ldap3 also uses the connect_timeout of the server for reading, if the connection sets nothing
    if not servers or any(has(server, "connect_timeout") or len(server.args) > 7 for server in servers):
        out.add("TMO502")
    for node in ast.walk(tree):
        # A urllib3 pool is fine if the requests set the timeout. The "requests" library always
        # does that for the pool that an adapter makes in these methods.
        if (
            isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("request", "urlopen", "request_encode_url", "request_encode_body")
            and has(node, "timeout")
        ) or (
            isinstance(node, ast.FunctionDef) and node.name in ("init_poolmanager", "proxy_manager_for")
        ):
            out |= URLLIB3_POOLS
            break
    return out


def _never_waits(tree: ast.AST, calls: list[tuple[ast.Call, str, list[ast.Call]]]) -> set[ast.expr]:
    """Clients that are only made to be shown or faked, and sockets that are never read."""
    out: set[ast.expr] = set()
    # Nothing can read from a socket that no name holds. Connecting ends without a timeout
    # too: the operating system gives up, after 135 s on Linux.
    sockets = {call for call, name, _ in calls if name == "socket.create_connection"}
    for node in ast.walk(tree) if sockets else ():
        if isinstance(node, ast.Expr):
            out |= sockets & {node.value}
        elif isinstance(node, ast.withitem) and not node.optional_vars:
            out |= sockets & {unwrapped(node.context_expr)}
    for call, name, _ in calls:
        if name == "socket.create_connection.close" and isinstance(call.func, ast.Attribute):
            out |= sockets & {call.func.value}
        if name.startswith("urllib3.exceptions."):
            out.update(call.args)  # an urllib3 exception takes the pool, and only prints it
        elif name.startswith("ldap3.") and any(
            kw.arg == "client_strategy" and _last_part(kw.value) in ("MOCK_SYNC", "MOCK_ASYNC") for kw in call.keywords
        ):
            out.add(call)
    return out


def _last_part(expr: ast.expr) -> object:
    """"MOCK_SYNC" for MOCK_SYNC, ldap3.MOCK_SYNC and the string itself."""
    if isinstance(expr, ast.Attribute):
        return expr.attr
    return expr.id if isinstance(expr, ast.Name) else _literal(expr)


def _with_texts(call: ast.Call, names: Names) -> ast.Call:
    """The same call, with the strings that its variables stand for."""
    keywords = [ast.keyword(kw.arg, names.text(kw.value)) for kw in call.keywords]
    return ast.Call(call.func, [names.text(arg) for arg in call.args], keywords)


def check(tree: ast.AST, lowest: Callable[[str], tuple[int, ...] | None]) -> Iterator[Finding]:
    """*lowest* maps a package name to the lowest version the project allows."""
    names = Names(tree)
    calls = list(names.resolved())
    covered = _covered(tree, calls)
    never_waits = _never_waits(tree, calls)
    for call, name, makers in sorted(calls, key=lambda c: (c[0].lineno, c[0].col_offset)):
        made = name.removesuffix(".connect") if makers and name.endswith(".connect") else ""
        known = _with_texts(call, names) if name in ENGINES or name in BY_TARGET else call
        rule = _driver(known) if name in ENGINES else BY_TARGET.get(made or name)
        if rule is None or rule.code in covered or name in covered or call in never_waits:
            continue
        if name in SET_LATER and call in names.limited:
            continue
        if made:
            texts = [_check_connect(call, name, rule, maker) for maker in makers] if made in rule.lazy else []
            text = texts[0] if all(texts) and texts else None
        else:
            text = _check_call(known, name, rule, lowest)
        if text:
            yield call.lineno, call.col_offset, text
