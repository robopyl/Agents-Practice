"""Command-line interface for Sales Analyser (composition root, R-05, R-11 to R-16)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from sales_analyser.analyser import SalesAnalyser
from sales_analyser.errors import SalesAnalyserError
from sales_analyser.exporters import exporters_for, prepare_output_dir
from sales_analyser.readers import default_reader_factory


def build_parser() -> argparse.ArgumentParser:
    """Build and return the argument parser for the Sales Analyser CLI."""
    parser = argparse.ArgumentParser(
        prog="python -m sales_analyser",
        description="Read sales records from supported input files and write per-product summaries.",
    )
    parser.add_argument(
        "inputs",
        metavar="INPUT",
        nargs="+",
        help="One or more input sales files.",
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
    """Parse CLI options, run the analysis pipeline, and return the exit code."""
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        if exc.code is None:
            return 0
        if isinstance(exc.code, int) and not isinstance(exc.code, bool):
            return exc.code
        return 1

    analyser = SalesAnalyser(default_reader_factory())
    exporters = exporters_for(args.format)
    output_dir = Path(args.output_dir)

    try:
        result = analyser.analyse(args.inputs)
        prepare_output_dir(output_dir)
        written_paths = [exporter.export(result, output_dir) for exporter in exporters]
    except SalesAnalyserError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1

    for invalid in result.invalid_records:
        print(
            f"WARNING {invalid.source} {invalid.location}: {invalid.reason}",
            file=sys.stderr,
        )
    if result.records_valid == 0:
        print("WARNING no valid records", file=sys.stderr)

    print(
        f"Read {result.records_read} records from {result.files_read} file(s): "
        f"{result.records_valid} valid, {len(result.invalid_records)} invalid."
    )
    for written in written_paths:
        print(f"Wrote {written}")

    return 0
