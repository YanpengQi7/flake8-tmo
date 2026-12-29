"""Find which library versions a project allows, from files next to the code."""
from __future__ import annotations

import re
import tomllib
from functools import lru_cache
from pathlib import Path

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

LOCKS = ("uv.lock", "poetry.lock")


def _toml(path: Path) -> dict:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _requirements(root: Path) -> list[str]:
    data = _toml(root / "pyproject.toml")
    project = data.get("project", {})
    out = list(project.get("dependencies", []))
    for group in project.get("optional-dependencies", {}).values():
        out += group
    for group in data.get("dependency-groups", {}).values():
        out += [d for d in group if isinstance(d, str)]
    for path in sorted(root.glob("requirements*.txt")):
        out += re.split(r"\r?\n", path.read_text(encoding="utf-8", errors="ignore"))
    return out


@lru_cache(maxsize=None)
def lowest_allowed(root: Path, package: str) -> tuple[int, ...] | None:
    """Lowest version of *package* that *root* declares, or None if unknown."""
    lows: list[Version] = []
    for text in _requirements(root):
        try:
            req = Requirement(text.split("#")[0].strip())
        except InvalidRequirement:
            continue
        if canonicalize_name(req.name) != package:
            continue
        for spec in req.specifier:
            if spec.operator in {">=", "==", "~=", ">", "==="}:
                try:
                    lows.append(Version(spec.version.replace(".*", "")))
                except InvalidVersion:
                    pass
    if not lows:
        for lock in LOCKS:
            for item in _toml(root / lock).get("package", []):
                if canonicalize_name(item.get("name", "")) == package:
                    try:
                        lows.append(Version(item["version"]))
                    except (KeyError, InvalidVersion):
                        pass
    return min(lows).release if lows else None


def for_file(filename: str, package: str) -> tuple[int, ...] | None:
    path = Path(filename).resolve()
    for parent in path.parents:
        if any((parent / n).exists() for n in ("pyproject.toml", *LOCKS)) or any(parent.glob("requirements*.txt")):
            found = lowest_allowed(parent, package)
            if found is not None:
                return found
        if (parent / ".git").exists():
            break
    return None
