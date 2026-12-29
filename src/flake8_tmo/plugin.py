from __future__ import annotations

import argparse
import ast
from collections.abc import Iterator
from importlib.metadata import version
from typing import Any, ClassVar

from flake8.exceptions import ExecutionError

from .rules import OPTIONAL_CODES
from .versions import for_file, parse_minimums
from .visitor import check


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
        parser.extend_default_ignore(list(OPTIONAL_CODES))

    @classmethod
    def parse_options(cls, options: argparse.Namespace) -> None:
        try:
            cls.versions = parse_minimums(i for i in options.tmo_min_versions if i)
        except ValueError as error:
            raise ExecutionError(f"tmo-min-versions: {error}") from None

    def run(self) -> Iterator[tuple[int, int, str, type]]:
        def lowest(package: str) -> tuple[int, ...] | None:
            return self.versions.get(package) or for_file(self.filename, package)

        for line, col, text in check(self.tree, lowest):
            yield line, col, text, type(self)
