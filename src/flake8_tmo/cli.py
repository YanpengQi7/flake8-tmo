"""The flake8-tmo command: check files without running flake8."""
from __future__ import annotations

import argparse
import ast
import glob
import io
import os
import re
import sys
import tokenize
import warnings
from collections.abc import Callable, Iterator
from fnmatch import fnmatchcase
from importlib.metadata import version
from pathlib import Path

from .rules import CODES, OPTIONAL_CODES
from .versions import for_file, parse_minimums
from .visitor import Finding, check

CLEAN, FOUND, FAILED = 0, 1, 2

# Other people's code, caches and version control. Virtual environments are
# recognised by the files inside them, because they can have any name.
SKIP_DIRS = frozenset(
    ".bzr .direnv .eggs .git .hg .ipynb_checkpoints .mypy_cache .nox .pytest_cache "
    ".ruff_cache .svn .tox .venv CVS __pycache__ __pypackages__ node_modules site-packages".split()
)
ENVIRONMENT_MARKERS = ("pyvenv.cfg", "conda-meta")

# The same comments that flake8 understands.
NOQA_LINE = re.compile(r"# noqa(?::[\s]?(?P<codes>[A-Z]+[0-9]+(?:[,\s]+[A-Z]+[0-9]+)*))?", re.IGNORECASE)
NOQA_FILE = re.compile(r"\s*# flake8[:=]\s*noqa", re.IGNORECASE)

EPILOG = """\
exit codes:
  0  no problems found
  1  problems found
  2  something could not be checked: a missing path, a directory without
     Python files, a file that cannot be read or parsed, or a bad option
"""


def _split(values: list[str]) -> list[str]:
    return [part.strip() for value in values for part in value.split(",") if part.strip()]


class _Failures:
    """Whatever could not be checked. Any of these makes the command fail."""

    def __init__(self) -> None:
        self.count = 0

    def add(self, path: str, reason: object) -> None:
        self.count += 1
        print(f"{path}: error: {reason}", file=sys.stderr)


def _is_environment(directory: str) -> bool:
    return any(os.path.exists(os.path.join(directory, marker)) for marker in ENVIRONMENT_MARKERS)


def _full_pattern(pattern: str) -> str:
    """A pattern with a slash is a path, relative to the current directory."""
    if "/" not in pattern:
        return pattern
    return os.path.normpath(os.path.join(glob.escape(os.getcwd()), pattern))


def _walk(root: str, exclude: list[str], failures: _Failures) -> Iterator[str]:
    def excluded(directory: str, name: str) -> bool:
        path = os.path.abspath(os.path.join(directory, name))
        return any(fnmatchcase(name, p) or fnmatchcase(path, p) for p in exclude)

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
            before = failures.count
            found = list(_walk(path, exclude, failures))
            if not found and failures.count == before:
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
        help="skip files and directories with a matching name or path, e.g. tests,'*_pb2.py'",
    )
    parser.add_argument(
        "--min-versions", action="append", default=[], metavar="NAME=VERSION",
        help="lowest library versions you support, e.g. redis=7.4 (default: read from your project files)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {version('flake8-tmo')}")
    return parser


def _plural(count: int, word: str) -> str:
    return f"{count} {word}{'' if count == 1 else 's'}"


def run(argv: list[str] | None = None) -> int:
    parser = _parser()
    options = parser.parse_args(argv)
    try:
        versions = parse_minimums(_split(options.min_versions))
    except ValueError as error:
        parser.error(f"argument --min-versions: {error}")
    ignored = tuple(_split(options.ignore))
    wanted = tuple(_split(options.extend_select))
    codes = {
        c for c in CODES
        if (c not in OPTIONAL_CODES or c.startswith(wanted)) and not c.startswith(ignored)
    }

    failures = _Failures()
    checked = found = unknown = 0
    exclude = [_full_pattern(p) for p in _split(options.exclude)]
    for path in _files(options.paths, exclude, failures):
        def lowest(package: str, path: str = path) -> tuple[int, ...] | None:
            return versions.get(package) or for_file(path, package)

        try:
            findings = check_source(Path(path).read_bytes(), lowest)
        except OSError as error:
            failures.add(path, error.strerror)
            continue
        except SyntaxError as error:
            where = f"{path}:{error.lineno}" if error.lineno else path
            failures.add(where, f"cannot parse: {error.msg}")
            continue
        except (ValueError, RecursionError, MemoryError) as error:
            failures.add(path, f"cannot parse: {error or type(error).__name__}")
            continue
        checked += 1
        for line, col, text in findings:
            code = text.split()[0]
            if code in codes:
                found += 1
                print(f"{path}:{line}:{col + 1}: {text}")
            elif code == "TMO902" and not code.startswith(ignored):
                unknown += 1

    sys.stdout.flush()
    say = [f"{_plural(found, 'problem')} in {_plural(checked, 'file')}."]
    if unknown:
        say.append(
            f"{_plural(unknown, 'more call')} with a URL that is not a literal: "
            "add --extend-select=TMO902 to see them."
        )
    if failures.count:
        say.append(f"{_plural(failures.count, 'error')}: not everything was checked.")
    print("\n".join(say), file=sys.stderr)
    return FAILED if failures.count else FOUND if found else CLEAN


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")  # a file name can hold any bytes
    try:
        return run()
    except BrokenPipeError:  # for example "flake8-tmo . | head"
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return FAILED
    except KeyboardInterrupt:
        return 130
