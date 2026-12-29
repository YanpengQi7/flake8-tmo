"""Work out which imported thing a called name refers to, scope by scope."""
from __future__ import annotations

import ast
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass, field

OTHER = ""  # bound to something that is not an import we can name


@dataclass(eq=False)
class Scope:
    kind: str  # "module", "function", "class" or "comprehension"
    parent: Scope | None = None
    bound: dict[str, list[str]] = field(default_factory=dict)
    # rebound through "global" or "nonlocal", so we cannot know when
    outside: dict[str, list[str]] = field(default_factory=dict)
    # names that a "global" or "nonlocal" statement sends to another scope
    sent_to: dict[str, Scope] = field(default_factory=dict)

    def visible(self) -> Iterator[Scope]:
        """This scope and the ones around it, without the classes it cannot see into."""
        yield self
        scope = self.parent
        while scope:
            if scope.kind != "class":
                yield scope
            scope = scope.parent

    def all(self, name: str) -> list[str]:
        return self.bound.get(name, []) + self.outside.get(name, [])


@dataclass(frozen=True)
class Call:
    node: ast.Call
    name: str
    attrs: tuple[str, ...]
    scope: Scope
    owner: Scope | None    # set if this function (or module) had bound the name
    before: tuple[str, ...]  # what it had bound the name to when the call runs


class Names(ast.NodeVisitor):
    """Visit nodes in the order Python runs them.

    Code in the same function sees the bindings made before it. A nested
    function runs later, so it sees every binding of the scopes around it.
    A name that may refer to more than one thing is not resolved.
    """

    def __init__(self, tree: ast.AST) -> None:
        self.scope = self.module = Scope("module")
        self.calls: list[Call] = []
        self.later: deque[tuple[Scope, ast.arguments, list[ast.AST]]] = deque()
        self.visit(tree)
        while self.later:
            self.scope, args, body = self.later.popleft()
            for arg in ast.walk(args):
                if isinstance(arg, ast.arg):
                    self.bind(arg.arg, OTHER)
            for node in body:
                self.visit(node)

    def resolved(self) -> Iterator[tuple[ast.Call, str]]:
        for call in self.calls:
            targets = self._targets(call)
            if len(targets) == 1 and OTHER not in targets:
                yield call.node, ".".join([*targets, *call.attrs])

    def _targets(self, call: Call) -> set[str]:
        if call.owner:
            return {*call.before, *call.owner.outside.get(call.name, [])}
        for scope in call.scope.visible():
            if scope.kind == "class":
                continue  # a class body runs in order, and the name was not bound yet
            scope = scope.sent_to.get(call.name, scope)
            if found := scope.all(call.name):
                return set(found)
        return set()

    def bind(self, name: str, target: str) -> None:
        scope = self.scope
        while scope.kind == "comprehension" and scope.parent:  # only := gets here
            scope = scope.parent
        if name in scope.sent_to:
            scope.sent_to[name].outside.setdefault(name, []).append(target)
        else:
            scope.bound.setdefault(name, []).append(target)

    # calls

    def visit_Call(self, node: ast.Call) -> None:
        self.generic_visit(node)
        attrs: list[str] = []
        func = node.func
        while isinstance(func, ast.Attribute):
            attrs.insert(0, func.attr)
            func = func.value
        if not isinstance(func, ast.Name):
            return
        owner = None
        for scope in self.scope.visible():
            if func.id in scope.sent_to:
                break
            if func.id in scope.bound:
                owner = scope
                break
            if scope.kind in {"function", "module"}:
                break
        before = tuple(owner.bound[func.id]) if owner else ()
        self.calls.append(Call(node, func.id, tuple(attrs), self.scope, owner, before))

    # things that bind a name

    def visit_Import(self, node: ast.Import) -> None:
        for a in node.names:
            top = a.name.split(".")[0]
            self.bind(a.asname or top, a.name if a.asname else top)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for a in node.names:
            if a.name != "*":
                known = node.module and not node.level
                self.bind(a.asname or a.name, f"{node.module}.{a.name}" if known else OTHER)

    def visit_Name(self, node: ast.Name) -> None:
        if not isinstance(node.ctx, ast.Load):
            self.bind(node.id, OTHER)

    def visit_Assign(self, node: ast.Assign) -> None:
        self.visit(node.value)
        for target in node.targets:
            self._assign(target, node.value)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.visit(node.annotation)
        if node.value:
            self.visit(node.value)
            self._assign(node.target, node.value)

    def _assign(self, target: ast.expr, value: ast.expr) -> None:
        # "except ImportError: redis = None" cannot be what a later call uses
        is_none = isinstance(value, ast.Constant) and value.value is None
        if not (is_none and isinstance(target, ast.Name)):
            self.visit(target)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        self.visit(node.value)
        self.visit(node.target)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self.visit(node.value)
        self.visit(node.target)

    def visit_For(self, node: ast.For | ast.AsyncFor) -> None:
        for child in (node.iter, node.target, *node.body, *node.orelse):
            self.visit(child)

    visit_AsyncFor = visit_For

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.name:
            self.bind(node.name, OTHER)
        self.generic_visit(node)

    def visit_MatchAs(self, node: ast.MatchAs | ast.MatchStar) -> None:
        if node.name:
            self.bind(node.name, OTHER)
        self.generic_visit(node)

    visit_MatchStar = visit_MatchAs

    def visit_MatchMapping(self, node: ast.MatchMapping) -> None:
        if node.rest:
            self.bind(node.rest, OTHER)
        self.generic_visit(node)

    # scopes

    def visit_Global(self, node: ast.Global) -> None:
        for name in node.names:
            if self.scope is not self.module:
                self.scope.sent_to[name] = self.module

    def visit_Nonlocal(self, node: ast.Nonlocal) -> None:
        for name in node.names:
            around = [s for s in self.scope.visible() if s is not self.scope and s.kind == "function"]
            for scope in around:
                if name in scope.sent_to or scope.all(name):
                    self.scope.sent_to[name] = scope.sent_to.get(name, scope)
                    break

    def _arguments(self, args: ast.arguments) -> None:
        """Defaults and annotations run where the function is defined."""
        for node in ast.walk(args):
            if isinstance(node, ast.arg) and node.annotation:
                self.visit(node.annotation)
        for default in (*args.defaults, *args.kw_defaults):
            if default:
                self.visit(default)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for decorator in node.decorator_list:
            self.visit(decorator)
        self._arguments(node.args)
        if node.returns:
            self.visit(node.returns)
        self.bind(node.name, OTHER)
        self.later.append((Scope("function", self.scope), node.args, node.body))

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._arguments(node.args)
        self.later.append((Scope("function", self.scope), node.args, [node.body]))

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for child in (*node.decorator_list, *node.bases, *node.keywords):
            self.visit(child)
        outer, self.scope = self.scope, Scope("class", self.scope)
        for child in node.body:
            self.visit(child)
        self.scope = outer
        self.bind(node.name, OTHER)

    def _comprehension(self, node: ast.ListComp | ast.SetComp | ast.GeneratorExp | ast.DictComp) -> None:
        first = node.generators[0].iter
        self.visit(first)  # runs outside the comprehension
        outer, self.scope = self.scope, Scope("comprehension", self.scope)
        for gen in node.generators:
            if gen.iter is not first:
                self.visit(gen.iter)
            for target in ast.walk(gen.target):
                if isinstance(target, ast.Name):
                    self.scope.bound[target.id] = [OTHER]
            for test in gen.ifs:
                self.visit(test)
        for part in (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,):
            if part:
                self.visit(part)
        self.scope = outer

    visit_ListComp = visit_SetComp = visit_GeneratorExp = visit_DictComp = _comprehension
