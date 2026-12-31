"""Find which library versions a project allows, from files next to the code."""
from __future__ import annotations

import ast
import codecs
import configparser
import re
import sys
import tomllib
import warnings
from collections.abc import Iterable, Iterator
from functools import lru_cache
from pathlib import Path
from typing import Any

from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

LOCKS = ("uv.lock", "poetry.lock")
REQUIREMENTS = ("requirements*.txt", "requirements/*.txt")
INCLUDE = re.compile(r"(?:-r|--requirement)[\s=]*(\S.*)")

Declared = tuple[str, SpecifierSet]


def _read(path: Path) -> str:
    try:
        if not path.is_file():
            return ""
        with path.open("rb") as file:
            start = file.read(2)
        # "pip freeze > requirements.txt" writes UTF-16 in the PowerShell that comes with Windows, and pip reads it
        encoding = "utf-16" if start in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE) else "utf-8-sig"
        return path.read_text(encoding=encoding, errors="ignore")
    except (OSError, ValueError):
        return ""


def _toml(path: Path) -> dict:
    try:
        return tomllib.loads(_read(path))
    except ValueError:
        return {}


# The files below belong to the user, so any value may have the wrong type.

def _table(value: Any, *keys: str) -> dict:
    for key in keys:
        value = value.get(key) if isinstance(value, dict) else None
    return value if isinstance(value, dict) else {}


def _strings(value: Any) -> list[str]:
    return [v for v in value if isinstance(v, str)] if isinstance(value, list) else []


def _parse(lines: Iterable[str]) -> Iterator[Declared]:
    for line in lines:
        try:
            req = Requirement(line.strip())
        except InvalidRequirement:
            continue
        yield canonicalize_name(req.name), req.specifier


def _requirements_file(path: Path, seen: set[Path]) -> Iterator[str]:
    path = path.resolve()
    if path in seen:
        return
    seen.add(path)
    text = re.sub(r"\\\r?\n", " ", _read(path))  # pip joins these lines too
    for line in text.splitlines():
        line = re.sub(r"(^|\s)#.*", "", line).strip()
        if include := INCLUDE.fullmatch(line):
            if "://" not in include[1]:
                yield from _requirements_file(path.parent / include[1], seen)
        else:
            yield re.split(r"\s--?[a-zA-Z]", line)[0]  # drop --hash and other options


def _setup_cfg(path: Path, section: str) -> Iterator[str]:
    parser = configparser.RawConfigParser()
    try:
        parser.read_string(_read(path))
    except configparser.Error:
        return
    if section == "options":
        values = [parser.get("options", "install_requires", fallback="")]
    else:
        values = [v for _, v in parser.items(section)] if parser.has_section(section) else []
    for value in values:
        yield from value.splitlines() if "\n" in value else value.split(";")


def _setup_py(path: Path, argument: str) -> Iterator[str]:
    """The strings in setup(install_requires=[...]), or in a variable given there. The file is not run."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # such as an invalid escape in a string
            tree = ast.parse(_read(path))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return
    variables = {
        target.id: node.value
        for node in tree.body if isinstance(node, ast.Assign) for target in node.targets if isinstance(target, ast.Name)
    }
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == argument:
            value = variables.get(node.value.id) if isinstance(node.value, ast.Name) else node.value
            if isinstance(value, (ast.List, ast.Tuple, ast.Dict, ast.Constant)):
                for part in ast.walk(value):
                    if isinstance(part, ast.Constant) and isinstance(part.value, str):
                        yield from part.value.splitlines()


def _poetry(table: dict) -> Iterator[Declared]:
    """Poetry and Pipfile style: name = "^5.0" or name = {version = "^5.0"}."""
    for name, value in table.items():
        for item in value if isinstance(value, list) else [value]:
            text = item.get("version") if isinstance(item, dict) else item
            if not isinstance(text, str):
                continue
            for part in text.split("|"):
                found = re.findall(r"([\^~<>=!]*)\s*(\d[\w.*+!-]*)", part)
                # only the lower limit matters here, so ^5.0 and ~5.0 are >=5.0
                spec = ",".join(({"": "==", "=": "==", "^": ">=", "~": ">="}.get(op, op)) + v for op, v in found)
                try:
                    yield canonicalize_name(name), SpecifierSet(spec)
                except InvalidSpecifier:
                    pass


def _required(root: Path) -> Iterator[Declared]:
    """What the project always installs."""
    data = _toml(root / "pyproject.toml")
    yield from _parse(_strings(_table(data, "project").get("dependencies")))
    yield from _poetry(_table(data, "tool", "poetry", "dependencies"))
    yield from _poetry(_table(_toml(root / "Pipfile"), "packages"))
    yield from _parse(_setup_cfg(root / "setup.cfg", "options"))
    yield from _parse(_setup_py(root / "setup.py", "install_requires"))


def _optional(root: Path) -> Iterator[Declared]:
    """Extras, development groups and requirements files."""
    data = _toml(root / "pyproject.toml")
    for groups in (_table(data, "project", "optional-dependencies"), _table(data, "dependency-groups")):
        for group in groups.values():
            yield from _parse(_strings(group))
    poetry = _table(data, "tool", "poetry")
    yield from _poetry(_table(poetry, "dev-dependencies"))
    for group in _table(poetry, "group").values():
        yield from _poetry(_table(group, "dependencies"))
    yield from _poetry(_table(_toml(root / "Pipfile"), "dev-packages"))
    yield from _parse(_setup_cfg(root / "setup.cfg", "options.extras_require"))
    yield from _parse(_setup_py(root / "setup.py", "extras_require"))
    seen: set[Path] = set()
    for pattern in REQUIREMENTS:
        for path in sorted(root.glob(pattern)):
            yield from _parse(_requirements_file(path, seen))


def _locked(root: Path) -> Iterator[Declared]:
    for lock in LOCKS:
        packages = _toml(root / lock).get("package")
        for item in packages if isinstance(packages, list) else []:
            name, version = (item.get("name"), item.get("version")) if isinstance(item, dict) else (0, 0)
            if isinstance(name, str) and isinstance(version, str):
                try:
                    yield canonicalize_name(name), SpecifierSet(f"=={version}")
                except InvalidSpecifier:
                    pass


def _just_below(release: tuple[int, ...]) -> tuple[int, ...]:
    """(8, 0) -> (7, <very large>): the newest version that "<8.0" lets in."""
    while release and release[-1] == 0:
        release = release[:-1]
    return (*release[:-1], release[-1] - 1, sys.maxsize) if release else (0,)


def _limit(specs: SpecifierSet) -> tuple[int, ...] | None:
    """The lowest version, or the highest if there is only an upper limit."""
    lows, highs = [], []
    for spec in specs:
        try:
            release = Version(spec.version.removesuffix(".*")).release
        except InvalidVersion:
            continue
        if spec.operator in {">=", "==", "~=", ">", "==="}:
            lows.append(release)
        elif spec.operator in {"<", "<="}:
            highs.append(_just_below(release) if spec.operator == "<" else release)
    # with only "<6", a fresh install gets the newest 5.x
    return max(lows) if lows else min(highs, default=None)


@lru_cache(maxsize=None)
def lowest_allowed(root: Path, package: str) -> tuple[int, ...] | None:
    """Lowest version of *package* that *root* declares, or None if unknown."""
    # A development group with a lower limit does not matter: it is installed together with the required packages.
    for source in (_required, _optional, _locked):
        limits = [_limit(specs) for name, specs in source(root) if name == package]
        found = [limit for limit in limits if limit is not None]
        if found:
            return min(found)
    return None


def parse_minimums(items: Iterable[str]) -> dict[str, tuple[int, ...]]:
    """Read "name=version" settings such as redis=7.4."""
    out = {}
    for item in items:
        match = re.fullmatch(r"([\w.-]+)\s*(?:=|==|>=)\s*([^\s=]+)", item.strip())
        try:
            if not match:
                raise InvalidVersion
            out[canonicalize_name(match[1])] = Version(match[2]).release
        except InvalidVersion:
            raise ValueError(f"expected name=version, e.g. redis=7.4, got {item!r}") from None
    return out


def for_file(filename: str, package: str) -> tuple[int, ...] | None:
    path = Path(filename).resolve()
    for parent in path.parents:
        found = lowest_allowed(parent, package)
        if found is not None:
            return found
        if (parent / ".git").exists():
            break
    return None
