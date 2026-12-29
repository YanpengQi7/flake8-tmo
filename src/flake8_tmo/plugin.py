from __future__ import annotations

import argparse
import ast
import re
from collections.abc import Iterator
from importlib.metadata import version
from typing import Any, ClassVar

from flake8.exceptions import ExecutionError
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from .versions import for_file
from .visitor import check


def _versions(items: list[str]) -> dict[str, tuple[int, ...]]:
    out = {}
    for item in items:
        match = re.fullmatch(r"([\w.-]+)\s*(?:=|==|>=)\s*([^\s=]+)", item.strip())
        try:
            if not match:
                raise InvalidVersion
            out[canonicalize_name(match[1])] = Version(match[2]).release
        except InvalidVersion:
            raise ExecutionError(
                f"tmo-min-versions: expected name=version, e.g. redis=7.4, got {item!r}"
            ) from None
    return out


class Plugin:
    name = "flake8-tmo"
    version = version("flake8-tmo")
    versions: ClassVar[dict[str, tuple[int, ...]]] = {}

    def __init__(self, tree: ast.AST, filename: str) -> None:
        self.tree = tree
        self.filename = filename

    @staticmethod
    def add_options(parser: Any) -> None:
        parser.add_option(
            "--tmo-min-versions", default="", parse_from_config=True, comma_separated_list=True,
            help="Lowest library versions you support, e.g. redis=8.0",
        )
        parser.extend_default_ignore(["TMO901", "TMO902"])

    @classmethod
    def parse_options(cls, options: argparse.Namespace) -> None:
        cls.versions = _versions([i for i in options.tmo_min_versions if i])

    def run(self) -> Iterator[tuple[int, int, str, type]]:
        def lowest(package: str) -> tuple[int, ...] | None:
            return self.versions.get(package) or for_file(self.filename, package)

        for line, col, text in check(self.tree, lowest):
            yield line, col, text, type(self)
