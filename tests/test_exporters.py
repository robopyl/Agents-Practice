"""Tests for summary exporters and output preparation (step 5, R-09 to R-11, R-13)."""

from __future__ import annotations

import csv
import io
import json
from decimal import Decimal
from pathlib import Path

import pytest

from sales_analyser.errors import OutputError
from sales_analyser.exporters import (
    CsvSummaryExporter,
    JsonSummaryExporter,
    SummaryExporter,
    exporters_for,
    prepare_output_dir,
)
from sales_analyser.models import AnalysisResult, ProductSummary

_BOM = b"\xef\xbb\xbf"


def _ae01_result() -> AnalysisResult:
    return AnalysisResult(
        products=[
            ProductSummary("Notebook", 5, Decimal("17.50")),
            ProductSummary("Pen", 13, Decimal("15.60")),
            ProductSummary("Stapler, heavy duty", 1, Decimal("7.95")),
        ],
        invalid_records=[],
        records_read=5,
        files_read=1,
    )


@pytest.mark.parametrize(
    ("exporter_cls", "expected_name"),
    [
        pytest.param(CsvSummaryExporter, "summary.csv", id="csv-exporter"),
        pytest.param(JsonSummaryExporter, "summary.json", id="json-exporter"),
    ],
)
def test_exporter_contract(
    exporter_cls: type[SummaryExporter],
    expected_name: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    exporter = exporter_cls()
    assert exporter.file_name == expected_name

    out_dir = tmp_path / "out"
    out_dir.mkdir()
    target = out_dir / expected_name
    target.write_text("stale content", encoding="utf-8")

    written = exporter.export(_ae01_result(), out_dir)
    assert written == target
    raw = target.read_bytes()
    assert not raw.startswith(_BOM)
    assert "stale content" not in raw.decode("utf-8")

    # Trying to write where a directory with the target filename exists raises OutputError.
    blocked_dir = tmp_path / "blocked"
    blocked_dir.mkdir()
    (blocked_dir / expected_name).mkdir()
    with pytest.raises(OutputError):
        exporter.export(_ae01_result(), blocked_dir)

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_csv_exporter_ae01_quotes_comma_and_no_totals_row(tmp_path: Path) -> None:
    path = CsvSummaryExporter().export(_ae01_result(), tmp_path)
    raw = path.read_bytes()
    assert not raw.startswith(_BOM)
    text = raw.decode("utf-8")
    assert text.splitlines() == [
        "product,quantity,revenue",
        "Notebook,5,17.50",
        "Pen,13,15.60",
        '"Stapler, heavy duty",1,7.95',
    ]
    rows = list(csv.reader(io.StringIO(text, newline="")))
    assert rows == [
        ["product", "quantity", "revenue"],
        ["Notebook", "5", "17.50"],
        ["Pen", "13", "15.60"],
        ["Stapler, heavy duty", "1", "7.95"],
    ]


def test_json_exporter_ae01_money_as_two_decimal_strings(tmp_path: Path) -> None:
    path = JsonSummaryExporter().export(_ae01_result(), tmp_path)
    raw = path.read_bytes()
    assert not raw.startswith(_BOM)
    data = json.loads(raw.decode("utf-8"))
    assert data == {
        "products": [
            {"product": "Notebook", "quantity": 5, "revenue": "17.50"},
            {"product": "Pen", "quantity": 13, "revenue": "15.60"},
            {"product": "Stapler, heavy duty", "quantity": 1, "revenue": "7.95"},
        ],
        "totals": {"quantity": 19, "revenue": "41.05"},
        "records": {"read": 5, "valid": 5, "invalid": 0},
    }
    assert isinstance(data["products"][0]["revenue"], str)
    assert isinstance(data["totals"]["revenue"], str)
    assert isinstance(data["products"][0]["quantity"], int)
    assert isinstance(data["totals"]["quantity"], int)


def test_json_and_csv_write_non_ascii_without_escaping(tmp_path: Path) -> None:
    result = AnalysisResult(
        products=[
            ProductSummary("Bolígrafo", 2, Decimal("1.70")),
            ProductSummary("Cuaderno", 1, Decimal("2.40")),
        ],
        invalid_records=[],
        records_read=2,
        files_read=1,
    )
    csv_path = CsvSummaryExporter().export(result, tmp_path)
    json_path = JsonSummaryExporter().export(result, tmp_path)

    csv_raw = csv_path.read_bytes()
    json_raw = json_path.read_bytes()
    assert not csv_raw.startswith(_BOM)
    assert not json_raw.startswith(_BOM)
    assert "Bolígrafo".encode("utf-8") in csv_raw
    assert "Bolígrafo".encode("utf-8") in json_raw
    assert b"\\u00ed" not in json_raw


def test_exporters_zero_products_ae07(tmp_path: Path) -> None:
    result = AnalysisResult(
        products=[],
        invalid_records=[],
        records_read=0,
        files_read=1,
    )
    csv_path = CsvSummaryExporter().export(result, tmp_path)
    json_path = JsonSummaryExporter().export(result, tmp_path)

    assert csv_path.read_text(encoding="utf-8").splitlines() == ["product,quantity,revenue"]
    assert json.loads(json_path.read_text(encoding="utf-8")) == {
        "products": [],
        "totals": {"quantity": 0, "revenue": "0.00"},
        "records": {"read": 0, "valid": 0, "invalid": 0},
    }


def test_prepare_output_dir_creates_nested_parents_and_raises_on_file(tmp_path: Path) -> None:
    nested = tmp_path / "a" / "b" / "c"
    prepare_output_dir(nested)
    assert nested.is_dir()

    existing_file = tmp_path / "not_a_dir"
    existing_file.write_text("file", encoding="utf-8")
    with pytest.raises(OutputError):
        prepare_output_dir(existing_file)


def test_exporters_for_returns_expected_strategies_and_order() -> None:
    both = exporters_for("both")
    assert [type(e) for e in both] == [CsvSummaryExporter, JsonSummaryExporter]
    assert [type(e) for e in exporters_for("csv")] == [CsvSummaryExporter]
    assert [type(e) for e in exporters_for("json")] == [JsonSummaryExporter]
    with pytest.raises(ValueError):
        exporters_for("xml")
