"""Work out which imported thing a called name refers to, scope by scope."""
from __future__ import annotations

import ast
from collections import Counter, deque
from collections.abc import Iterator
from dataclasses import dataclass, field

OTHER = ""  # bound to something that is not an import we can name

# After these a new timeout is too late: a socket has waited already, and an HTTPConnection has made its socket.
WAITS = frozenset(
    "recv recv_into recvfrom recvfrom_into recvmsg recvmsg_into connect request endheaders getresponse".split()
)


@dataclass(eq=False)
class Result:
    """What a name is bound to by "name = call(...)"."""
    call: ast.Call


Target = str | Result
Branch = tuple[tuple[ast.AST, int], ...]  # the "if", "for" and so on around some code, and which part of each it is in


@dataclass(eq=False)
class Scope:
    kind: str  # "module", "function", "class" or "comprehension"
    parent: Scope | None = None
    bound: dict[str, list[Target]] = field(default_factory=dict)
    # the branch that made each of these bindings, or None if the name still holds the same object
    branches: dict[str, list[Branch | None]] = field(default_factory=dict)
    # rebound through "global" or "nonlocal", so we cannot know when
    outside: dict[str, list[Target]] = field(default_factory=dict)
    # names that a "global" or "nonlocal" statement sends to another scope
    sent_to: dict[str, Scope] = field(default_factory=dict)
    # every time a name got a value, in this scope or through "global": the text and its branch, or None if not a text
    texts: dict[str, list[tuple[ast.expr, Branch] | None]] = field(default_factory=dict)

    def visible(self) -> Iterator[Scope]:
        """This scope and the ones around it, without the classes it cannot see into."""
        yield self
        scope = self.parent
        while scope:
            if scope.kind != "class":
                yield scope
            scope = scope.parent

    def all(self, name: str) -> list[Target]:
        return self.bound.get(name, []) + self.outside.get(name, [])


@dataclass(frozen=True)
class Call:
    node: ast.Call
    name: str | Result
    attrs: tuple[str, ...]
    scope: Scope
    owner: Scope | None    # set if this function (or module) had bound the name
    before: tuple[Target, ...]  # what it had bound the name to when the call runs


def _dotted(node: ast.expr) -> str:
    """"x" or "x.y", or nothing for a longer expression."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return f"{node.value.id}.{node.attr}"
    return ""


def _is_text(expr: ast.expr) -> bool:
    return isinstance(expr, ast.JoinedStr) or isinstance(expr, ast.Constant) and isinstance(expr.value, str)


def _is_none(values: list[ast.expr]) -> bool:
    return any(isinstance(value, ast.Constant) and value.value is None for value in values)


def _is_fallback(value: ast.expr) -> bool:
    """None, or cast(Any, None), which is None for a type checker that does not accept it."""
    if isinstance(value, ast.Call) and len(value.args) == 2 and _dotted(value.func) in ("cast", "typing.cast", "t.cast"):
        value = value.args[1]
    return _is_none([value])


def unwrapped(expr: ast.expr) -> ast.expr:
    """The call in "with closing(call()) as x", because closing() returns what it gets."""
    if isinstance(expr, ast.Call) and len(expr.args) == 1 and _dotted(expr.func) in ("closing", "contextlib.closing"):
        return expr.args[0]
    return expr


class Names(ast.NodeVisitor):
    """Visit nodes in the order Python runs them.

    Code in the same function sees the bindings made before it. A nested
    function runs later, so it sees every binding of the scopes around it.
    A name that may refer to more than one thing is not resolved.
    """

    def __init__(self, tree: ast.AST) -> None:
        self.scope = self.module = Scope("module")
        self.calls: list[Call] = []
        self.branch: Branch = ()
        self.waited: set[ast.Call] = set()  # may have waited for the server by now
        self.limited: set[ast.Call] = set()  # got a timeout after they were made, complete after resolved()
        # where each name is read: the scope, the branch, and if this function (or class) had given it a value by then
        self.reads: dict[ast.expr, tuple[Scope, Branch, bool]] = {}
        # how often "x.name = ..." is in the file, for each name, or a method with that name, which may be a property
        self.attributes: Counter[str] = Counter()
        self.later: deque[tuple[Scope, ast.arguments, list[ast.AST]]] = deque()
        self.visit(tree)
        while self.later:
            self.scope, args, body = self.later.popleft()
            for arg in ast.walk(args):
                if isinstance(arg, ast.arg):
                    self.bind(arg.arg, OTHER)
            for node in body:
                self.visit(node)

    def resolved(self) -> Iterator[tuple[ast.Call, str, list[ast.Call]]]:
        """Every call with its name.

        For a method of an object that another call made, such as
        "ftp = FTP(); ftp.connect()", also that other call, or all of them if
        different branches make the same kind of object.
        """
        made_by = {call.node: call for call in self.calls}
        for call in self.calls:
            targets = self._targets(call)
            makers = [t.call for t in targets if isinstance(t, Result)]
            if makers and not call.attrs:
                continue  # proxy("close") calls the object, it does not make another one
            if call.attrs == ("settimeout",) and not _is_none(call.node.args):
                # visit_Call did this for the bindings in the same function
                self.limited.update(m for m in makers if not any(isinstance(t, Result) and t.call is m for t in call.before))
            if makers and len(makers) == len(targets):
                targets = {self._name(made_by[m]) if m in made_by else OTHER for m in makers}
            if len(targets) == 1 and isinstance(name := targets.pop(), str) and name:
                yield call.node, ".".join([name, *call.attrs]), sorted(makers, key=lambda m: (m.lineno, m.col_offset))

    def text(self, expr: ast.expr) -> ast.expr:
        """The string that a name stands for, if it can be no other. Anything else is returned as it is."""
        if isinstance(expr, (ast.List, ast.Tuple)):
            return type(expr)([self.text(item) for item in expr.elts], expr.ctx)
        if expr not in self.reads:
            return expr
        name = _dotted(expr)
        read_in, branch, had_value = self.reads[expr]
        here = self._function(read_in)
        if isinstance(expr, ast.Attribute):
            # "self.url" is known only in the function that sets it, and if no other code in the file sets a "url"
            scopes = [here] if self.attributes[expr.attr] == 1 else []
        else:
            scopes = [scope.sent_to.get(name, scope) for scope in read_in.visible()]
        for scope in scopes:
            if name in scope.texts:
                values = scope.texts[name]
                if len(values) != 1 or values[0] is None:
                    return expr
                value, made_in = values[0]
                # A nested function starts with no branch, so for it the value must not be in one either.
                sure = made_in == branch[:len(made_in)] and (had_value or scope is not here)
                return value if sure else expr
        return expr

    def _name(self, call: Call) -> str:
        """The name of a call that does not itself depend on another call."""
        targets = self._targets(call)
        name = targets.pop() if len(targets) == 1 else OTHER
        return ".".join([name, *call.attrs]) if name and isinstance(name, str) else OTHER

    def _targets(self, call: Call) -> set[Target]:
        if isinstance(call.name, Result):
            return {call.name}
        if call.owner:
            return {*call.before, *call.owner.outside.get(call.name, [])}
        for scope in call.scope.visible():
            if scope.kind == "class":
                continue  # a class body runs in order, and the name was not bound yet
            scope = scope.sent_to.get(call.name, scope)
            if found := scope.all(call.name):
                return set(found)
        return set()

    def _here(self) -> Scope:
        """The scope that an assignment binds a name in."""
        return self._function(self.scope)

    @staticmethod
    def _function(scope: Scope) -> Scope:
        while scope.kind == "comprehension" and scope.parent:
            scope = scope.parent
        return scope

    def _held(self, scope: Scope, name: str) -> list[ast.Call]:
        """The calls that may have made what *name* holds now: not replaced since, and not made in another branch."""
        out = []
        for target, branch in zip(reversed(scope.bound.get(name, [])), reversed(scope.branches.get(name, []))):
            if branch is None or any(a is b and i != j for (a, i), (b, j) in zip(branch, self.branch)):
                continue
            if isinstance(target, Result):
                out.append(target.call)
            if branch == self.branch[:len(branch)]:
                break
        return out

    def _limit(self, calls: list[ast.Call]) -> None:
        self.limited.update(call for call in calls if call not in self.waited)

    def bind(self, name: str, target: Target, same_object: bool = False, text: ast.expr | None = None) -> None:
        scope = self._here()
        self._got_value(name, text)
        if name in scope.sent_to:
            scope.sent_to[name].outside.setdefault(name, []).append(target)
        else:
            scope.bound.setdefault(name, []).append(target)
            scope.branches.setdefault(name, []).append(None if same_object else self.branch)

    def _got_value(self, name: str, text: ast.expr | None) -> None:
        here = self._here()
        if "." in name:
            self.attributes[name.partition(".")[2]] += 1
        scope = here.sent_to.get(name, here)
        # what "global" sets, it sets at a time we do not know
        scope.texts.setdefault(name, []).append((text, self.branch) if text and scope is here else None)

    # calls

    def visit_Call(self, node: ast.Call) -> None:
        self.generic_visit(node)
        attrs: list[str] = []
        func = node.func
        while isinstance(func, ast.Attribute):
            attrs.insert(0, func.attr)
            func = func.value
        if isinstance(func, ast.Call) and attrs:  # FTP().connect()
            self.calls.append(Call(node, Result(func), tuple(attrs), self.scope, None, ()))
        if not isinstance(func, ast.Name):
            return
        # "self.ftp" is a name of its own, but only inside the function that assigns it
        here = self._here()
        if len(attrs) > 1 and (dotted := f"{func.id}.{attrs[0]}") in here.bound:
            before = tuple(here.bound[dotted])
            self.calls.append(Call(node, dotted, tuple(attrs[1:]), self.scope, here, before))
            self._used(node, attrs[1:], self._held(here, dotted))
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
        if owner and attrs:
            self._used(node, attrs, self._held(owner, func.id))

    def _used(self, node: ast.Call, attrs: list[str], made: list[ast.Call]) -> None:
        if attrs[0] in WAITS:
            self.waited.update(made)
        elif attrs == ["settimeout"] and not _is_none(node.args):
            self._limit(made)

    # branches

    def _visit_in(self, node: ast.AST, part: int, body: list) -> None:
        outer, self.branch = self.branch, (*self.branch, (node, part))
        for child in body:
            self.visit(child)
        self.branch = outer

    def visit_If(self, node: ast.If) -> None:
        self.visit(node.test)
        self._visit_in(node, 0, node.body)
        self._visit_in(node, 1, node.orelse)

    def visit_While(self, node: ast.While) -> None:
        self.visit(node.test)
        self._visit_in(node, 0, node.body)
        for child in node.orelse:
            self.visit(child)

    def visit_Try(self, node: ast.Try) -> None:
        self._visit_in(node, 0, node.body)
        for handler in node.handlers:  # not another part of the "try": the body has run up to the exception
            self._visit_in(handler, 0, [handler])
        self._visit_in(node, 0, node.orelse)
        for child in node.finalbody:
            self.visit(child)

    visit_TryStar = visit_Try

    def visit_Match(self, node: ast.Match) -> None:
        self.visit(node.subject)
        for part, case in enumerate(node.cases):
            self._visit_in(node, part, [case])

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
            else:  # may replace every name so far
                for name in list(self._here().texts):
                    self._got_value(name, None)

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Load):
            self.reads[node] = (self.scope, self.branch, node.id in self._here().texts)
        else:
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
        name = _dotted(target)
        if name and _is_fallback(value):
            self._got_value(name, None)
            return
        if isinstance(target, ast.Attribute) and target.attr == "timeout" and not _is_none([value]):
            here, owner = self._here(), _dotted(target.value)
            self._limit([*self._held(here, owner), *(t.call for t in here.outside.get(owner, []) if isinstance(t, Result))])
        if name and isinstance(value, ast.Call):
            self.bind(name, Result(value))
        elif name and _is_text(value) and (isinstance(target, ast.Name) or name.startswith("self.")):
            self.bind(name, OTHER, text=value)
        else:
            self.visit(target)

    def visit_withitem(self, node: ast.withitem) -> None:
        self.visit(node.context_expr)
        if node.optional_vars:
            self._assign(node.optional_vars, unwrapped(node.context_expr))

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.visit(node.value)
        if isinstance(node.ctx, ast.Load):
            if (name := _dotted(node)).startswith("self."):
                self.reads[node] = (self.scope, self.branch, name in self._here().texts)
            return
        if name := _dotted(node):
            self.bind(name, OTHER)
        # after "ftp.timeout = 5" we no longer know what ftp.connect() does
        owner = _dotted(node.value) if node.attr != "addheaders" else ""  # only the headers of an urllib opener
        if owner and any(isinstance(target, Result) for target in self._here().all(owner)):
            self.bind(owner, OTHER, same_object=True)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        self.visit(node.value)
        self.visit(node.target)

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self.visit(node.value)
        self.visit(node.target)

    def visit_For(self, node: ast.For | ast.AsyncFor) -> None:
        self.visit(node.iter)
        self._visit_in(node, 0, [node.target, *node.body])
        for child in node.orelse:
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
        if self.scope.kind == "class":
            self.attributes[node.name] += 1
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
                    self.scope.texts[target.id] = [None]
            for test in gen.ifs:
                self.visit(test)
        for part in (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,):
            if part:
                self.visit(part)
        self.scope = outer

    visit_ListComp = visit_SetComp = visit_GeneratorExp = visit_DictComp = _comprehension
