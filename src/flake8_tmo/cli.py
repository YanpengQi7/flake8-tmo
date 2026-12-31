"""The flake8-tmo command: check files without running flake8."""
from __future__ import annotations

import argparse
import ast
import errno
import glob
import io
import json
import os
import re
import sys
import tokenize
import tomllib
import warnings
from collections.abc import Callable, Iterator
from fnmatch import fnmatch, fnmatchcase
from importlib.metadata import version
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .rules import CODES, OPTIONAL_CODES, TITLES
from .versions import for_file, parse_minimums
from .visitor import Finding, check

CLEAN, FOUND, FAILED = 0, 1, 2
HOME = "https://github.com/YanpengQi7/flake8-tmo"

# Other people's code, caches and version control. Virtual environments are
# recognised by the files inside them, because they can have any name.
SKIP_DIRS = frozenset(
    ".bzr .direnv .eggs .git .hg .ipynb_checkpoints .mypy_cache .nox .pytest_cache "
    ".ruff_cache .svn .tox .venv CVS __pycache__ __pypackages__ node_modules site-packages".split()
)
ENVIRONMENT_MARKERS = ("pyvenv.cfg", "conda-meta")

# Only for a hint: tests are checked like all other code.
TESTS = ("tests", "test", "test_*.py", "*_test.py", "conftest.py")

# The same comments that flake8 understands.
NOQA_LINE = re.compile(r"# noqa(?::[\s]?(?P<codes>[A-Z]+[0-9]+(?:[,\s]+[A-Z]+[0-9]+)*))?", re.IGNORECASE)
NOQA_FILE = re.compile(r"\s*# flake8[:=]\s*noqa", re.IGNORECASE)

EPILOG = """\
exit codes:
  0  no problems found
  1  problems found
  2  something could not be checked: a missing path, a directory without
     Python files, a file that cannot be read or parsed, or a bad option

settings can also be in pyproject.toml:
  [tool.flake8-tmo]
  exclude = ["tests", "*_pb2.py"]
  ignore = ["TMO501"]
"""
CONFIG_KEYS = ("exclude", "ignore", "extend-select", "min-versions")


# Calls that are a problem only below this version: the code, the version, and an older one as an example
OLD_VERSIONS = {"redis": ("TMO101", "8.0", "7.4"), "sqlalchemy": ("TMO205", "2.1", "2.0")}


def _split(values: list[str]) -> list[str]:
    return [part.strip() for value in values for part in value.split(",") if part.strip()]


class _Failures:
    """Whatever could not be checked. Any of these makes the command fail."""

    def __init__(self, style: str) -> None:
        self.style = style
        self.found: list[dict[str, Any]] = []

    def add(self, path: str, reason: object, line: int | None = None) -> None:
        self.found.append({"path": path, "line": line, "message": str(reason)})
        text = f"{path}:{line}: error: {reason}" if line else f"{path}: error: {reason}"
        print(text, file=sys.stderr)
        if self.style == "github":
            print(_annotation(text, "cannot check", file=path, line=line))


def _annotation(text: str, title: str, **where: object) -> str:
    """A line that GitHub Actions shows next to the code."""
    def escape(value: object, more: str = "") -> str:
        return "".join(f"%{ord(c):02X}" if c in "%\r\n" + more else c for c in str(value))

    if where.get("file"):
        where["file"] = str(where["file"]).replace(os.sep, "/")  # GitHub does not find a file by its Windows path
    fields = {**where, "title": title}
    given = ",".join(f"{key}={escape(value, ':,')}" for key, value in fields.items() if value)
    return f"::error {given}::{escape(text)}"


def _sarif(found: list[dict[str, Any]], errors: list[dict[str, Any]]) -> dict[str, Any]:
    """The format that GitHub code scanning reads."""
    def location(item: dict[str, Any]) -> dict[str, Any]:
        path = Path(item["path"])
        if path.is_absolute() and path.is_relative_to(Path.cwd()):
            path = path.relative_to(Path.cwd())
        # "C:/x" is not a path in a URI, so a file outside the current directory needs file:///C:/x on Windows
        uri = path.as_uri() if path.drive and path.is_absolute() else quote(path.as_posix())
        place: dict[str, Any] = {"artifactLocation": {"uri": uri}}
        if item["line"]:
            place["region"] = {"startLine": item["line"], "startColumn": item.get("column", 1)}
        return {"physicalLocation": place}

    rules = [
        {
            "id": code,
            "shortDescription": {"text": TITLES[code]},
            "help": {"text": f"A server that hangs without closing the connection makes this wait forever. See {HOME}#rules"},
            "helpUri": f"{HOME}#rules",
            "defaultConfiguration": {"level": "warning"},
            "properties": {"tags": ["reliability"]},
        }
        for code in sorted({f["code"] for f in found})
    ]
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {
                "name": "flake8-tmo", "version": version("flake8-tmo"), "informationUri": HOME, "rules": rules,
            }},
            "invocations": [{
                "executionSuccessful": not errors,
                "toolExecutionNotifications": [
                    {"level": "error", "message": {"text": e["message"]}, "locations": [location(e)]} for e in errors
                ],
            }],
            "results": [
                {"ruleId": f["code"], "level": "warning", "message": {"text": f["message"]}, "locations": [location(f)]}
                for f in found
            ],
        }],
    }


def _is_environment(directory: str) -> bool:
    return any(os.path.exists(os.path.join(directory, marker)) for marker in ENVIRONMENT_MARKERS)


def _full_pattern(pattern: str, base: str) -> str:
    """A pattern with a slash (on Windows also a backslash) is a path, relative to *base*."""
    if "/" not in pattern and os.sep not in pattern:
        return pattern
    return os.path.normpath(os.path.join(glob.escape(base), pattern))


def _walk(root: str, exclude: list[str], failures: _Failures) -> Iterator[str]:
    def excluded(directory: str, name: str) -> bool:
        path = os.path.abspath(os.path.join(directory, name))
        return any(fnmatch(name, p) or fnmatch(path, p) for p in exclude)  # like flake8, ignores case on Windows

    def unreadable(error: OSError) -> None:
        failures.add(os.path.normpath(error.filename), error.strerror)

    for directory, dirs, files in os.walk(root, onerror=unreadable):
        dirs[:] = sorted(
            d for d in dirs
            if d not in SKIP_DIRS and not d.endswith(".egg") and not excluded(directory, d)
            and not _is_environment(os.path.join(directory, d))
        )
        for name in sorted(files):
            path = os.path.normpath(os.path.join(directory, name))
            if not name.endswith(".py") or excluded(directory, name):
                continue
            if os.path.exists(path) and not os.path.isfile(path):
                failures.add(path, "not a regular file")  # reading a pipe could block forever
            else:
                yield path


def _files(paths: list[str], exclude: list[str], failures: _Failures) -> Iterator[str]:
    seen = set()
    for path in paths:
        if os.path.isdir(path):
            before = len(failures.found)
            found = list(_walk(path, exclude, failures))
            if not found and len(failures.found) == before:
                failures.add(path, "no Python files found")
        else:
            found = [path]  # if it does not exist, reading it says so
        for file in found:
            if (key := os.path.abspath(file)) not in seen:
                seen.add(key)
                yield file


def _noqa_lines(lines: list[str]) -> dict[int, str]:
    """The text to search for "# noqa", by line number.

    A line that goes on inside a string or after a backslash counts as one.
    """
    out = dict(enumerate(lines, 1))
    try:
        tokens = list(tokenize.generate_tokens(iter(lines).__next__))
    except (tokenize.TokenError, SyntaxError):
        return out
    first = None
    for token in tokens:
        if token.type in (tokenize.DEDENT, tokenize.ENDMARKER):
            continue
        first = first or token.start[0]
        if token.type in (tokenize.NL, tokenize.NEWLINE):
            last = token.end[0]
            out.update(dict.fromkeys(range(first, last + 1), "".join(lines[first - 1:last])))
            first = None
    return out


def _silenced(code: str, line: str) -> bool:
    match = NOQA_LINE.search(line)
    if not match:
        return False
    return match["codes"] is None or code.startswith(tuple(re.split(r"[,\s]+", match["codes"])))


def check_source(source: bytes, lowest: Callable[[str], tuple[int, ...] | None]) -> list[Finding]:
    """All findings in one file that no comment silences.

    Raises SyntaxError, ValueError, RecursionError or MemoryError if Python
    cannot parse the source.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # such as an invalid escape in a string
        tree = ast.parse(source)
    encoding, _ = tokenize.detect_encoding(io.BytesIO(source).readline)
    lines = io.TextIOWrapper(io.BytesIO(source), encoding).readlines()
    if any(NOQA_FILE.match(line) for line in lines):
        return []
    findings = list(check(tree, lowest))
    if not findings:
        return []
    noqa = _noqa_lines(lines)
    return [f for f in findings if not _silenced(f[2].split()[0], noqa.get(f[0], ""))]


def _codes(value: str) -> str:
    for code in _split([value]):
        if not any(known.startswith(code) for known in CODES):
            raise argparse.ArgumentTypeError(f"no rule starts with {code!r}")
    return value


def _config() -> tuple[Path, dict[str, list[str]]]:
    """[tool.flake8-tmo] from the nearest pyproject.toml that has it, up to the root of the repository.

    Raises ValueError if it cannot be used: a setting must not be skipped silently.
    """
    here = Path.cwd()
    for folder in (here, *here.parents):
        path = folder / "pyproject.toml"
        if path.is_file():
            try:
                tool = tomllib.loads(path.read_text(encoding="utf-8")).get("tool")
            except (OSError, ValueError) as error:
                raise ValueError(f"{path}: {error}") from None
            table = tool.get("flake8-tmo") if isinstance(tool, dict) else None
            if table is not None:
                return folder, _check_config(path, table)
        if (folder / ".git").exists():
            break
    return here, {}


def _check_config(path: Path, table: Any) -> dict[str, list[str]]:
    where = f"{path}: [tool.flake8-tmo]"
    if not isinstance(table, dict):
        raise ValueError(f"{where} must be a table")
    out = {}
    for key, value in table.items():
        if key not in CONFIG_KEYS:
            raise ValueError(f"{where} has no setting {key!r}, only {', '.join(CONFIG_KEYS)}")
        out[key] = [value] if isinstance(value, str) else value
        if not isinstance(out[key], list) or not all(isinstance(v, str) for v in out[key]):
            raise ValueError(f"{where} {key} must be a list of strings")
        if key in ("ignore", "extend-select"):
            try:
                _codes(",".join(out[key]))
            except argparse.ArgumentTypeError as error:
                raise ValueError(f"{where} {key}: {error}") from None
    return out


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flake8-tmo",
        description="Find database, Redis and network clients created without a timeout.",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "paths", nargs="*", default=["."], metavar="PATH",
        help="files or directories to check (default: the current directory)",
    )
    parser.add_argument(
        "--extend-select", action="append", default=[], type=_codes, metavar="CODES",
        help=f"also report these optional codes: {', '.join(OPTIONAL_CODES)}",
    )
    parser.add_argument(
        "--ignore", action="append", default=[], type=_codes, metavar="CODES",
        help="do not report these codes, e.g. TMO501 or TMO5",
    )
    parser.add_argument(
        "--exclude", action="append", default=[], metavar="PATTERNS",
        help="skip files and directories with a matching name or path, e.g. \"tests,*_pb2.py\"",
    )
    parser.add_argument(
        "--min-versions", action="append", default=[], metavar="NAME=VERSION",
        help="lowest library versions you support, e.g. redis=7.4 (default: read from your project files)",
    )
    parser.add_argument(
        "--format", choices=("text", "github", "json", "sarif"), default="text",
        help="text (default), github (annotations in GitHub Actions), json, or sarif (GitHub code scanning)",
    )
    parser.add_argument(
        "--isolated", action="store_true",
        help="do not read [tool.flake8-tmo] from pyproject.toml",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('flake8-tmo')}")
    return parser


def _in_tests(path: str) -> bool:
    return any(fnmatchcase(part, pattern) for part in Path(path).parts for pattern in TESTS)


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def run(argv: list[str] | None = None) -> int:
    parser = _parser()
    options = parser.parse_args(argv)
    try:
        base, config = (Path.cwd(), {}) if options.isolated else _config()
        versions = parse_minimums(_split(config.get("min-versions", [])))
    except ValueError as error:
        parser.error(str(error))
    try:
        versions |= parse_minimums(_split(options.min_versions))
    except ValueError as error:
        parser.error(f"argument --min-versions: {error}")
    if options.format == "github":
        for stream in (sys.stdout, sys.stderr):  # what GitHub reads, but not what Python writes on Windows
            stream.reconfigure(encoding="utf-8", errors=stream.errors)
    ignored = tuple(_split(config.get("ignore", []) + options.ignore))
    wanted = tuple(_split(config.get("extend-select", []) + options.extend_select))
    codes = {
        c for c in CODES
        if (c not in OPTIONAL_CODES or c.startswith(wanted)) and not c.startswith(ignored)
    }
    exclude = [_full_pattern(p, str(base)) for p in _split(config.get("exclude", []))]
    exclude += [_full_pattern(p, os.getcwd()) for p in _split(options.exclude)]

    failures = _Failures(options.format)
    found: list[dict[str, Any]] = []
    checked = unknown = 0
    no_version = dict.fromkeys(OLD_VERSIONS, 0)
    for path in _files(options.paths, exclude, failures):
        def lowest(package: str, path: str = path) -> tuple[int, ...] | None:
            found = versions.get(package) or for_file(path, package)
            if found is None:
                no_version[package] += 1  # asked only for a call that an old version would block in
            return found

        try:
            findings = check_source(Path(path).read_bytes(), lowest)
        except OSError as error:
            failures.add(path, error.strerror)
            continue
        except SyntaxError as error:
            failures.add(path, f"cannot parse: {error.msg}", error.lineno)
            continue
        except (ValueError, RecursionError, MemoryError) as error:
            failures.add(path, f"cannot parse: {error or type(error).__name__}")
            continue
        checked += 1
        for line, col, text in findings:
            code, _, message = text.partition(" ")
            if code in codes:
                found.append({"path": path, "line": line, "column": col + 1, "code": code, "message": message})
                full = f"{path}:{line}:{col + 1}: {text}"
                if options.format == "text":
                    print(full)
                elif options.format == "github":
                    print(_annotation(full, code, file=path, line=line, col=col + 1))
            elif code == "TMO902" and not code.startswith(ignored):
                unknown += 1

    if options.format == "json":
        print(json.dumps({"findings": found, "errors": failures.found, "files_checked": checked}, indent=2))
    elif options.format == "sarif":
        print(json.dumps(_sarif(found, failures.found), indent=2))
    sys.stdout.flush()
    say = [f"{_plural(len(found), 'problem')} in {_plural(checked, 'file')}."]
    if in_tests := sum(_in_tests(f["path"]) for f in found):
        say.append(f"{in_tests} of them in tests: add --exclude=\"{','.join(TESTS)}\" to skip those.")
    if unknown:
        say.append(
            f"{_plural(unknown, 'more call')} with a URL that is not a literal: "
            "add --extend-select=TMO902 to see them."
        )
    for package, count in no_version.items():
        code, fixed, old = OLD_VERSIONS[package]
        if count and code in codes:
            say.append(
                f"{_plural(count, 'more call')} without a timeout, a problem only with {package} below {fixed}. "
                f"No project file gives a lowest version: add --min-versions={package}={old} if you use an old one."
            )
    if failures.found:
        say.append(f"{_plural(len(failures.found), 'error')}: not everything was checked.")
    print("\n".join(say), file=sys.stderr)
    return FAILED if failures.found else FOUND if found else CLEAN


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # a file name can hold any bytes
    try:
        return run()
    except OSError as error:  # for example "flake8-tmo . | head"
        # Windows can call a closed pipe an invalid argument
        if not isinstance(error, BrokenPipeError) and not (os.name == "nt" and error.errno == errno.EINVAL):
            raise
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return FAILED
    except KeyboardInterrupt:
        return 130
