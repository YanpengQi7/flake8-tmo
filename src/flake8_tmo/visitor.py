from __future__ import annotations

import ast
from collections.abc import Callable, Iterator
from urllib.parse import parse_qs, urlsplit

from .rules import BY_TARGET, Rule

Finding = tuple[int, int, str]


class Imports(ast.NodeVisitor):
    """Collect import bindings; drop any name that is also bound another way."""

    def __init__(self) -> None:
        self.names: dict[str, str] = {}
        self.rebound: set[str] = set()

    def _bind(self, local: str, target: str) -> None:
        old = self.names.setdefault(local, target)
        if old != target:
            self.rebound.add(local)  # two different imports: ambiguous

    def visit_Import(self, node: ast.Import) -> None:
        for a in node.names:
            if a.asname:
                self._bind(a.asname, a.name)
            else:
                top = a.name.split(".")[0]
                self._bind(top, top)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for a in node.names:
            local = a.asname or a.name
            if node.level or not node.module:
                self.rebound.add(local)
            elif a.name != "*":
                self._bind(local, f"{node.module}.{a.name}")

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Store):
            self.rebound.add(node.id)

    def visit_arg(self, node: ast.arg) -> None:
        self.rebound.add(node.arg)
        self.generic_visit(node)

    def _definition(self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef) -> None:
        self.rebound.add(node.name)
        self.generic_visit(node)

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _definition

    def resolve(self, node: ast.expr) -> str | None:
        parts: list[str] = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if not isinstance(node, ast.Name) or node.id in self.rebound:
            return None
        base = self.names.get(node.id)
        return ".".join([base, *reversed(parts)]) if base else None


def _url(call: ast.Call, rule: Rule) -> ast.expr | None:
    for kw in call.keywords:
        if kw.arg in rule.url_args:
            return kw.value
    if rule.url_position is not None and len(call.args) > rule.url_position:
        return call.args[rule.url_position]
    return None


def _url_state(expr: ast.expr, rule: Rule) -> bool | None:
    """True: timeout is in the URL. False: it is not. None: cannot tell."""
    if not (isinstance(expr, ast.Constant) and isinstance(expr.value, str)):
        return None
    wanted = {k.lower() for k in rule.any_of}
    if "://" in expr.value:
        try:
            query = urlsplit(expr.value).query
        except ValueError:  # malformed URL
            return None
        found = {k.lower() for k in parse_qs(query, keep_blank_values=True)}
    else:  # libpq "key=value" DSN or a bare host name
        found = {p.split("=", 1)[0].strip().lower() for p in expr.value.split() if "=" in p}
    return bool(wanted & found)


def _at_least(version: tuple[int, ...], wanted: tuple[int, ...]) -> bool:
    """Compare release tuples so that (8,) equals (8, 0)."""
    size = max(len(version), len(wanted))
    return version + (0,) * (size - len(version)) >= wanted + (0,) * (size - len(wanted))


def check(tree: ast.AST, lowest: Callable[[str], tuple[int, ...] | None]) -> Iterator[Finding]:
    """*lowest* maps a package name to the lowest version the project allows."""
    imports = Imports()
    imports.visit(tree)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)]
    default_timeout = any(imports.resolve(c.func) == "socket.setdefaulttimeout" for c in calls)
    for call in calls:
        name = imports.resolve(call.func)
        rule = BY_TARGET.get(name) if name else None
        if rule is None or name is None:
            continue
        if rule.code == "TMO501" and default_timeout:
            continue
        kws = {k.arg: k.value for k in call.keywords}
        if None in kws or any(isinstance(a, ast.Starred) for a in call.args):
            continue
        if name in rule.lazy and not call.args and "host" not in kws:
            continue
        if rule.skip_if & kws.keys():
            continue
        where = (call.lineno, call.col_offset)
        given = [kws[k] for k in rule.any_of if k in kws]
        given += [call.args[i] for t, i in rule.positional if t == name and len(call.args) > i]
        if given:
            if all(isinstance(v, ast.Constant) and v.value is None for v in given):
                yield (*where, f"TMO901 {name}: timeout explicitly disabled with None")
            continue
        url = _url(call, rule)
        if url is not None:
            state = _url_state(url, rule)
            if state:
                continue
            if state is None:
                yield (*where, f"TMO902 {name}: no timeout here, and the URL cannot be checked")
                continue
        if rule.fixed_in:
            low = lowest(rule.fixed_in[0])
            # unknown: a fresh install gets the fixed version
            if low is None or _at_least(low, rule.fixed_in[1]):
                continue
        yield (*where, f"{rule.code} {rule.message.format(call=name)}")
