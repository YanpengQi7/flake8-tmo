from __future__ import annotations

import ast
import re
from collections.abc import Callable, Iterator
from urllib.parse import parse_qsl, urlsplit

from .names import Names
from .rules import BY_TARGET, Rule

Finding = tuple[int, int, str]
DSN = re.compile(r"(\w+)\s*=\s*('(?:[^'\\]|\\.)*'|\S*)")  # libpq "key=value key='value'"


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


def _url_state(expr: ast.expr, rule: Rule) -> str:
    """"set", "missing", "no limit", or "unknown" if we cannot tell."""
    if isinstance(expr, (ast.List, ast.Tuple)):  # pymongo takes a list of hosts
        states = {_url_state(item, rule) for item in expr.elts}
        return next((s for s in ("set", "unknown", "no limit") if s in states), "missing")
    if not (isinstance(expr, ast.Constant) and isinstance(expr.value, str)):
        return "unknown"
    if "://" in expr.value:
        try:
            pairs = parse_qsl(urlsplit(expr.value).query, keep_blank_values=True)
        except ValueError:  # malformed URL
            return "unknown"
    else:
        pairs = [(k, v.strip("'")) for k, v in DSN.findall(expr.value)]
    wanted = {k.lower() for k in rule.any_of}
    given = [v for k, v in pairs if k.lower() in wanted]
    if not given:
        return "missing"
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
    expr = kws.get(name) or (call.args[position] if len(call.args) > position else None)
    return None if expr is None or _literal(expr) is None else expr


def _check_call(call: ast.Call, name: str, rule: Rule, lowest: Callable) -> str | None:
    kws = {k.arg: k.value for k in call.keywords}
    if None in kws or any(isinstance(a, ast.Starred) for a in call.args):
        return None
    if name in rule.lazy and not call.args and "host" not in kws:
        return None
    if rule.skip_if & kws.keys():
        return None
    message = rule.message.format(call=name)
    nested = _nested(call, kws, rule)
    if nested is not None:
        if not isinstance(nested, ast.Dict) or not all(isinstance(k, ast.Constant) for k in nested.keys):
            return None
        kws = {k.value: v for k, v in zip(nested.keys, nested.values)}
        message = rule.nested_message.format(call=name)
    given = [kws[k] for k in rule.any_of if k in kws]
    given += [call.args[i] for t, i in rule.positional if t == name and len(call.args) > i]
    state = "missing"
    if given:
        values = [_literal(v) for v in given]
        if all(v is None for v in values):
            return f"TMO901 {name}: timeout explicitly disabled with None"
        if not all(v is None or _no_limit(v, rule) for v in values):
            return None
        state = "no limit"
    elif (url := _url(call, rule)) is not None:
        state = _url_state(url, rule)
        if state == "set":
            return None
        if state == "unknown":
            return f"TMO902 {name}: no timeout here, and the URL cannot be checked"
    if rule.fixed_in:
        low = lowest(rule.fixed_in[0])
        # unknown: a fresh install gets the fixed version
        if low is None or _at_least(low, rule.fixed_in[1]):
            return None
    if state == "no limit":
        return f"{rule.code} {name}: a timeout of 0 means no limit here, so it can block forever"
    return f"{rule.code} {message}"


def check(tree: ast.AST, lowest: Callable[[str], tuple[int, ...] | None]) -> Iterator[Finding]:
    """*lowest* maps a package name to the lowest version the project allows."""
    calls = list(Names(tree).resolved())
    default_timeout = any(
        name == "socket.setdefaulttimeout" and call.args and _literal(call.args[0]) is not None
        for call, name in calls
    )
    for call, name in sorted(calls, key=lambda c: (c[0].lineno, c[0].col_offset)):
        rule = BY_TARGET.get(name)
        if rule is None or (rule.code == "TMO501" and default_timeout):
            continue
        text = _check_call(call, name, rule, lowest)
        if text:
            yield call.lineno, call.col_offset, text
