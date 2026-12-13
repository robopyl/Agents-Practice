"""End-to-end CLI tests covering acceptance examples AE-01 to AE-15 (step 6)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sales_analyser.cli import main

INPUTS_DIR = Path("acceptance/inputs")
_BOM = b"\xef\xbb\xbf"


def test_ae01_valid_csv(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_dir = tmp_path / "ae01"
    code = main([str(INPUTS_DIR / "sales_valid.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert captured.err == ""
    assert "Read 5 records from 1 file(s): 5 valid, 0 invalid." in captured.out.splitlines()
    assert captured.out.count("Wrote ") == 2
    assert f"Wrote {out_dir / 'summary.csv'}" in captured.out
    assert f"Wrote {out_dir / 'summary.json'}" in captured.out

    assert (out_dir / "summary.csv").read_text(encoding="utf-8").splitlines() == [
        "product,quantity,revenue",
        "Notebook,5,17.50",
        "Pen,13,15.60",
        '"Stapler, heavy duty",1,7.95',
    ]
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8")) == {
        "products": [
            {"product": "Notebook", "quantity": 5, "revenue": "17.50"},
            {"product": "Pen", "quantity": 13, "revenue": "15.60"},
            {"product": "Stapler, heavy duty", "quantity": 1, "revenue": "7.95"},
        ],
        "totals": {"quantity": 19, "revenue": "41.05"},
        "records": {"read": 5, "valid": 5, "invalid": 0},
    }


def test_ae02_valid_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_dir = tmp_path / "ae02"
    code = main([str(INPUTS_DIR / "sales_valid.json"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert captured.err == ""
    assert "Read 5 records from 1 file(s): 5 valid, 0 invalid." in captured.out.splitlines()
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))["totals"] == {
        "quantity": 19,
        "revenue": "41.05",
    }


def test_ae03_several_files_and_different_prices(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae03"
    code = main(
        [
            str(INPUTS_DIR / "sales_valid.csv"),
            str(INPUTS_DIR / "sales_extra.json"),
            "--output-dir",
            str(out_dir),
        ]
    )
    captured = capsys.readouterr()

    assert code == 0
    assert "Read 7 records from 2 file(s): 7 valid, 0 invalid." in captured.out.splitlines()
    assert (out_dir / "summary.csv").read_text(encoding="utf-8").splitlines() == [
        "product,quantity,revenue",
        "Marker,4,9.00",
        "Notebook,5,17.50",
        "Pen,18,20.60",
        '"Stapler, heavy duty",1,7.95',
    ]
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))["totals"] == {
        "quantity": 28,
        "revenue": "55.05",
    }


def test_ae04_csv_with_invalid_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae04"
    code = main([str(INPUTS_DIR / "sales_mixed.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert "Read 12 records from 1 file(s): 5 valid, 7 invalid." in captured.out.splitlines()
    err_lines = captured.err.splitlines()
    assert len(err_lines) == 7
    assert "line 5:" in err_lines[0] and "quantity" in err_lines[0]
    assert "line 6:" in err_lines[1] and "product" in err_lines[1]
    assert "line 7:" in err_lines[2] and "unit_price" in err_lines[2]
    assert "line 8:" in err_lines[3] and "quantity" in err_lines[3]
    assert "line 9:" in err_lines[4] and "unit_price" in err_lines[4]
    assert "line 11:" in err_lines[5] and "unit_price" in err_lines[5]
    assert "line 12:" in err_lines[6] and "wrong number of fields" in err_lines[6]

    assert (out_dir / "summary.csv").read_text(encoding="utf-8").splitlines() == [
        "product,quantity,revenue",
        "Marker,2,4.50",
        "Notebook,1,3.50",
        "Pen,12,14.40",
        "pen,1,1.20",
    ]
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))["totals"] == {
        "quantity": 16,
        "revenue": "23.60",
    }


def test_ae05_json_with_invalid_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae05"
    code = main([str(INPUTS_DIR / "sales_mixed.json"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert "Read 10 records from 1 file(s): 3 valid, 7 invalid." in captured.out.splitlines()
    err_lines = captured.err.splitlines()
    assert len(err_lines) == 7
    assert "record 3:" in err_lines[0] and "quantity" in err_lines[0]
    assert "record 4:" in err_lines[1] and "unit_price" in err_lines[1]
    assert "record 5:" in err_lines[2] and "product" in err_lines[2]
    assert "record 6:" in err_lines[3] and "unit_price" in err_lines[3]
    assert "record 7:" in err_lines[4] and "not an object" in err_lines[4]
    assert "record 9:" in err_lines[5] and "quantity" in err_lines[5]
    assert "record 10:" in err_lines[6] and "product" in err_lines[6]

    assert (out_dir / "summary.csv").read_text(encoding="utf-8").splitlines() == [
        "product,quantity,revenue",
        "Pen,5,6.00",
        "Stapler,1,7.95",
    ]
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))["totals"] == {
        "quantity": 6,
        "revenue": "13.95",
    }


def test_ae06_utf8_bom_and_accents(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae06"
    code = main([str(INPUTS_DIR / "sales_bom.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert "Read 2 records from 1 file(s): 2 valid, 0 invalid." in captured.out.splitlines()

    csv_raw = (out_dir / "summary.csv").read_bytes()
    json_raw = (out_dir / "summary.json").read_bytes()
    assert not csv_raw.startswith(_BOM)
    assert not json_raw.startswith(_BOM)
    assert "Bolígrafo".encode("utf-8") in json_raw
    assert b"\\u00ed" not in json_raw


def test_ae07_no_records_prints_warning_and_writes_empty_summaries(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae07"
    code = main([str(INPUTS_DIR / "header_only.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert "Read 0 records from 1 file(s): 0 valid, 0 invalid." in captured.out.splitlines()
    assert "WARNING no valid records" in captured.err.splitlines()
    assert (out_dir / "summary.csv").read_text(encoding="utf-8").splitlines() == [
        "product,quantity,revenue"
    ]
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8")) == {
        "products": [],
        "totals": {"quantity": 0, "revenue": "0.00"},
        "records": {"read": 0, "valid": 0, "invalid": 0},
    }


def test_ae08_choosing_output_format_leaves_other_files_untouched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    csv_dir = tmp_path / "ae08-csv"
    csv_dir.mkdir()
    other_file = csv_dir / "summary.json"
    other_file.write_text("keep-me\n", encoding="utf-8")

    code_csv = main(
        [str(INPUTS_DIR / "sales_valid.csv"), "--output-dir", str(csv_dir), "--format", "csv"]
    )
    out_csv = capsys.readouterr()
    assert code_csv == 0
    assert out_csv.out.count("Wrote ") == 1
    assert (csv_dir / "summary.csv").is_file()
    assert other_file.read_text(encoding="utf-8") == "keep-me\n"

    json_dir = tmp_path / "ae08-json"
    code_json = main(
        [str(INPUTS_DIR / "sales_valid.csv"), "--output-dir", str(json_dir), "--format", "json"]
    )
    out_json = capsys.readouterr()
    assert code_json == 0
    assert out_json.out.count("Wrote ") == 1
    assert (json_dir / "summary.json").is_file()
    assert not (json_dir / "summary.csv").exists()


def test_ae09_unsupported_format(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_dir = tmp_path / "ae09"
    code = main([str(INPUTS_DIR / "sales.xml"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 1
    assert captured.out == ""
    assert captured.err.startswith("ERROR ")
    assert "sales.xml" in captured.err
    assert ".xml" in captured.err
    assert ".csv" in captured.err
    assert ".json" in captured.err
    assert ".tsv" in captured.err
    assert not out_dir.exists()


@pytest.mark.parametrize("filename", ["malformed.json", "not_a_list.json"])
def test_ae10_malformed_json(
    filename: str, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / filename
    code = main([str(INPUTS_DIR / filename), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 1
    assert captured.out == ""
    assert captured.err.startswith("ERROR ")
    assert filename in captured.err
    assert not out_dir.exists()


def test_ae11_csv_missing_required_columns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae11"
    code = main([str(INPUTS_DIR / "semicolon.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 1
    assert captured.err.startswith("ERROR ")
    assert "semicolon.csv" in captured.err
    assert "quantity" in captured.err
    assert "unit_price" in captured.err
    assert not out_dir.exists()


def test_ae12_file_not_utf8(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_dir = tmp_path / "ae12"
    code = main([str(INPUTS_DIR / "latin1.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 1
    assert captured.err.startswith("ERROR ")
    assert "latin1.csv" in captured.err
    assert "utf-8" in captured.err.lower()
    assert "Traceback" not in captured.err
    assert not out_dir.exists()


def test_ae13_missing_input_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_dir = tmp_path / "ae13"
    code = main([str(INPUTS_DIR / "does_not_exist.csv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 1
    assert captured.err.startswith("ERROR ")
    assert "does_not_exist.csv" in captured.err
    assert "Traceback" not in captured.err
    assert not out_dir.exists()


def test_ae14_all_or_nothing_with_several_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "ae14"
    out_dir.mkdir()
    sentinel = out_dir / "summary.csv"
    sentinel.write_text("sentinel\n", encoding="utf-8")

    code = main(
        [
            str(INPUTS_DIR / "sales_valid.csv"),
            str(INPUTS_DIR / "malformed.json"),
            "--output-dir",
            str(out_dir),
        ]
    )
    captured = capsys.readouterr()

    assert code == 1
    assert captured.err.startswith("ERROR ")
    assert "malformed.json" in captured.err
    assert sentinel.read_text(encoding="utf-8") == "sentinel\n"
    assert not (out_dir / "summary.json").exists()


@pytest.mark.parametrize(
    "argv",
    [
        pytest.param([], id="ae15a"),
        pytest.param(["acceptance/inputs/sales_valid.csv", "--output-dir", "out/ae15", "--format", "xml"], id="ae15b"),
        pytest.param(["acceptance/inputs/sales_valid.csv"], id="ae15c"),
    ],
)
def test_ae15_usage_errors(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    code = main(argv)
    captured = capsys.readouterr()

    assert code == 2
    assert "usage" in captured.err.lower()


def test_all_records_invalid_prints_record_warnings_then_no_valid_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bad_csv = tmp_path / "all_bad.csv"
    bad_csv.write_text("product,quantity,unit_price\n,1,1.20\nPen,0,1.20\n", encoding="utf-8")
    out_dir = tmp_path / "out"

    code = main([str(bad_csv), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    err_lines = captured.err.splitlines()
    assert len(err_lines) == 3
    assert err_lines[0].startswith("WARNING ") and "line 2:" in err_lines[0]
    assert err_lines[1].startswith("WARNING ") and "line 3:" in err_lines[1]
    assert err_lines[2] == "WARNING no valid records"


def test_folder_input_and_unwritable_output_dir_return_exit_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out_dir = tmp_path / "unused"
    code_folder = main([str(INPUTS_DIR), "--output-dir", str(out_dir)])
    err_folder = capsys.readouterr().err
    assert code_folder == 1
    assert err_folder.startswith("ERROR ")
    assert not out_dir.exists()

    blocking_file = tmp_path / "not_a_dir"
    blocking_file.write_text("x", encoding="utf-8")
    code_out = main([str(INPUTS_DIR / "sales_valid.csv"), "--output-dir", str(blocking_file)])
    err_out = capsys.readouterr().err
    assert code_out == 1
    assert err_out.startswith("ERROR ")
    assert "Traceback" not in err_out


def test_ae17_valid_tsv(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_dir = tmp_path / "ae17"
    code = main([str(INPUTS_DIR / "sales_valid.tsv"), "--output-dir", str(out_dir)])
    captured = capsys.readouterr()

    assert code == 0
    assert captured.err == ""
    assert "Read 5 records from 1 file(s): 5 valid, 0 invalid." in captured.out.splitlines()
    assert (out_dir / "summary.csv").read_text(encoding="utf-8").splitlines() == [
        "product,quantity,revenue",
        "Notebook,5,17.50",
        "Pen,13,15.60",
        '"Stapler, heavy duty",1,7.95',
    ]
    assert json.loads((out_dir / "summary.json").read_text(encoding="utf-8"))["totals"] == {
        "quantity": 19,
        "revenue": "41.05",
    }
