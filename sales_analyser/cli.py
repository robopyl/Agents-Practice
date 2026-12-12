"""Command-line interface for Sales Analyser."""

from __future__ import annotations

import argparse
from collections.abc import Sequence


def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser for the Sales Analyser CLI."""
    parser = argparse.ArgumentParser(
        prog="python -m sales_analyser",
        description="Read sales records from CSV/JSON files and write per-product summaries.",
    )
    parser.add_argument(
        "inputs",
        metavar="INPUT",
        nargs="+",
        help="One or more input CSV or JSON files.",
    )
    parser.add_argument(
        "--output-dir",
        metavar="DIR",
        required=True,
        help="Directory where summary files will be written.",
    )
    parser.add_argument(
        "--format",
        choices=("csv", "json", "both"),
        default="both",
        help="Output summary format (default: both).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Parse CLI options and return the process exit code."""
    parser = build_parser()
    try:
        parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code is None:
            return 0
        if isinstance(exc.code, int) and not isinstance(exc.code, bool):
            return exc.code
        return 1
    return 0
