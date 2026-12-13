"""Tests for CLI option parsing and package skeleton (step 1, R-11, R-15)."""

from __future__ import annotations

from pathlib import Path

import pytest

from sales_analyser import __version__
from sales_analyser.cli import build_parser, main


def test_package_version() -> None:
    assert __version__ == "1.0.0.dev0"


def test_parse_single_input_defaults_format_to_both() -> None:
    args = build_parser().parse_args(["sales.csv", "--output-dir", "out"])
    assert args.inputs == ["sales.csv"]
    assert args.output_dir == "out"
    assert args.format == "both"


@pytest.mark.parametrize("fmt", ["csv", "json", "both"])
def test_parse_multiple_inputs_and_format(fmt: str) -> None:
    args = build_parser().parse_args(
        ["a.csv", "b.json", "--output-dir", "out/dir", "--format", fmt]
    )
    assert args.inputs == ["a.csv", "b.json"]
    assert args.output_dir == "out/dir"
    assert args.format == fmt


def test_main_valid_options_returns_zero(tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    code = main(
        [
            "acceptance/inputs/sales_valid.csv",
            "--output-dir",
            str(out_dir),
            "--format",
            "csv",
        ]
    )
    assert code == 0
    assert (out_dir / "summary.csv").is_file()


def test_main_help_exits_zero_and_lists_options(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["--help"])
    captured = capsys.readouterr()
    assert code == 0
    assert "usage" in captured.out.lower()
    assert "INPUT" in captured.out
    assert "--output-dir" in captured.out
    assert "--format" in captured.out


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param([], id="ae15a-no-arguments"),
        pytest.param(
            [
                "acceptance/inputs/sales_valid.csv",
                "--output-dir",
                "out/ae15",
                "--format",
                "xml",
            ],
            id="ae15b-invalid-format",
        ),
        pytest.param(
            ["acceptance/inputs/sales_valid.csv"],
            id="ae15c-missing-output-dir",
        ),
        pytest.param(
            ["a.csv", "--output-dir", "out", "--unknown"],
            id="unknown-option",
        ),
    ],
)
def test_usage_errors_return_two(
    argv: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(argv)
    captured = capsys.readouterr()
    assert code == 2
    assert "usage" in captured.err.lower()
