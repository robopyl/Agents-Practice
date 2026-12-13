"""Tests for input readers and ReaderFactory (step 3, R-01 to R-03, R-13, §7.2)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from sales_analyser.errors import (
    MalformedFileError,
    UnreadableFileError,
    UnsupportedFormatError,
)
from sales_analyser.models import RawRecord
from sales_analyser.readers import (
    CsvSalesReader,
    JsonSalesReader,
    ReaderFactory,
    SalesReader,
    TsvSalesReader,
    default_reader_factory,
)

INPUTS_DIR = Path("acceptance/inputs")


def _write_sample(tmp_path: Path, kind: str, content: str) -> Path:
    file_path = tmp_path / f"sample.{kind}"
    file_path.write_text(content, encoding="utf-8")
    return file_path


# --------------------------------------------------------------------------- LSP contract tests (plan §4.3)


@pytest.mark.parametrize(
    ("kind", "reader_cls", "valid_content", "malformed_content", "expected_locations"),
    [
        pytest.param(
            "csv",
            CsvSalesReader,
            "product,quantity,unit_price\nPen,2,1.20\nNotebook,1,3.50\n",
            "product,quantity\nPen,2\n",
            ["line 2", "line 3"],
            id="csv-reader",
        ),
        pytest.param(
            "json",
            JsonSalesReader,
            '[{"product":"Pen","quantity":2,"unit_price":1.20},{"product":"Notebook","quantity":1,"unit_price":3.50}]',
            '[{"product":"Pen"}',
            ["record 1", "record 2"],
            id="json-reader",
        ),
        pytest.param(
            "tsv",
            TsvSalesReader,
            "product\tquantity\tunit_price\nPen\t2\t1.20\nNotebook\t1\t3.50\n",
            "product\tquantity\nPen\t2\n",
            ["line 2", "line 3"],
            id="tsv-reader",
        ),
    ],
)
def test_reader_contract(
    kind: str,
    reader_cls: type[SalesReader],
    valid_content: str,
    malformed_content: str,
    expected_locations: list[str],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    reader = reader_cls()
    valid_file = _write_sample(tmp_path, kind, valid_content)

    records = reader.read(str(valid_file))
    assert [r.location for r in records] == expected_locations
    assert [r.values["product"] for r in records if r.values is not None] == ["Pen", "Notebook"]
    assert all(r.source == str(valid_file) for r in records)

    with pytest.raises(UnreadableFileError):
        reader.read(str(tmp_path / f"missing.{kind}"))
    with pytest.raises(UnreadableFileError):
        reader.read(str(tmp_path))

    bad_utf8 = tmp_path / f"latin1.{kind}"
    bad_utf8.write_bytes(b"\xed")
    with pytest.raises(MalformedFileError):
        reader.read(str(bad_utf8))

    malformed = tmp_path / f"malformed.{kind}"
    malformed.write_text(malformed_content, encoding="utf-8")
    with pytest.raises(MalformedFileError):
        reader.read(str(malformed))

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


# --------------------------------------------------------------------------- requirements.md §7.2 (11 rows)


@pytest.mark.parametrize(
    ("filename", "expected_cls"),
    [
        ("sales.csv", CsvSalesReader),
        ("SALES.CSV", CsvSalesReader),
        ("sales.json", JsonSalesReader),
        ("sales.tsv", TsvSalesReader),
        ("SALES.TSV", TsvSalesReader),
    ],
)
def test_section_7_2_row_01_factory_resolves_case_insensitive_extensions(
    filename: str, expected_cls: type[SalesReader]
) -> None:
    factory = default_reader_factory()
    assert isinstance(factory.reader_for(filename), expected_cls)


def test_section_7_2_row_02_utf8_with_and_without_bom(tmp_path: Path) -> None:
    csv_reader = CsvSalesReader()
    bom_records = csv_reader.read(str(INPUTS_DIR / "sales_bom.csv"))
    assert len(bom_records) == 2
    assert bom_records[0].values is not None
    assert bom_records[0].values["product"] == "Bolígrafo"

    json_bom = tmp_path / "bom.json"
    json_bom.write_bytes(b'\xef\xbb\xbf[{"product": "Bol\xc3\xadgrafo", "quantity": 2, "unit_price": 0.85}]')
    json_records = JsonSalesReader().read(str(json_bom))
    assert len(json_records) == 1
    assert json_records[0].values is not None
    assert json_records[0].values["product"] == "Bolígrafo"


def test_section_7_2_row_03_csv_reordered_header_and_extra_columns(tmp_path: Path) -> None:
    csv_path = tmp_path / "reordered.csv"
    csv_path.write_text(
        " date , unit_price , product , quantity \n"
        "2026-11-02,1.20,Pen,10\n",
        encoding="utf-8",
    )
    records = CsvSalesReader().read(str(csv_path))
    assert records == [
        RawRecord(
            source=str(csv_path),
            location="line 2",
            values={"product": "Pen", "quantity": "10", "unit_price": "1.20"},
        )
    ]


def test_section_7_2_row_04_header_only_csv_and_empty_json_array(tmp_path: Path) -> None:
    assert CsvSalesReader().read(str(INPUTS_DIR / "header_only.csv")) == []

    empty_json = tmp_path / "empty.json"
    empty_json.write_text("[]", encoding="utf-8")
    assert JsonSalesReader().read(str(empty_json)) == []


@pytest.mark.parametrize(
    ("filename", "expected_ext"),
    [
        ("sales.xml", ".xml"),
        ("sales.txt", ".txt"),
        ("sales", "(no extension)"),
    ],
)
def test_section_7_2_row_05_unsupported_extensions(filename: str, expected_ext: str) -> None:
    factory = default_reader_factory()
    with pytest.raises(UnsupportedFormatError) as exc_info:
        factory.reader_for(filename)
    message = str(exc_info.value)
    assert filename in message
    assert expected_ext in message
    assert ".csv" in message
    assert ".json" in message
    assert ".tsv" in message


def test_section_7_2_row_06_missing_path_and_folder(tmp_path: Path) -> None:
    for reader in (CsvSalesReader(), JsonSalesReader()):
        with pytest.raises(UnreadableFileError):
            reader.read(str(INPUTS_DIR / "does_not_exist.csv"))
        with pytest.raises(UnreadableFileError):
            reader.read(str(tmp_path))


def test_section_7_2_row_07_non_utf8_file() -> None:
    with pytest.raises(MalformedFileError) as exc_info:
        CsvSalesReader().read(str(INPUTS_DIR / "latin1.csv"))
    assert "utf-8" in str(exc_info.value).lower()


def test_section_7_2_row_08_empty_csv_file(tmp_path: Path) -> None:
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_bytes(b"")
    with pytest.raises(MalformedFileError):
        CsvSalesReader().read(str(empty_csv))


def test_section_7_2_row_09_csv_missing_required_columns() -> None:
    with pytest.raises(MalformedFileError) as exc_info:
        CsvSalesReader().read(str(INPUTS_DIR / "semicolon.csv"))
    message = str(exc_info.value)
    assert "quantity" in message
    assert "unit_price" in message


def test_section_7_2_row_10_invalid_json() -> None:
    with pytest.raises(MalformedFileError):
        JsonSalesReader().read(str(INPUTS_DIR / "malformed.json"))


def test_section_7_2_row_11_json_top_level_not_array() -> None:
    with pytest.raises(MalformedFileError):
        JsonSalesReader().read(str(INPUTS_DIR / "not_a_list.json"))


# --------------------------------------------------------------------------- acceptance inputs & edge cases


def test_sales_mixed_csv_returns_12_records_with_problem_only_on_line_12() -> None:
    records = CsvSalesReader().read(str(INPUTS_DIR / "sales_mixed.csv"))
    assert len(records) == 12
    assert [r.location for r in records] == [f"line {n}" for n in range(2, 14)]
    problems = [(r.location, r.problem) for r in records if r.problem is not None]
    assert problems == [("line 12", "wrong number of fields")]
    line_12 = next(r for r in records if r.location == "line 12")
    assert line_12.values is None


def test_sales_mixed_json_returns_10_records_with_decimal_numbers_and_problem_on_record_7() -> None:
    records = JsonSalesReader().read(str(INPUTS_DIR / "sales_mixed.json"))
    assert len(records) == 10
    assert [r.location for r in records] == [f"record {n}" for n in range(1, 11)]
    problems = [(r.location, r.problem) for r in records if r.problem is not None]
    assert problems == [("record 7", "not an object")]
    assert records[0].values is not None
    assert isinstance(records[0].values["unit_price"], Decimal)
    assert records[0].values["unit_price"] == Decimal("1.20")
    assert records[8].values is not None
    assert isinstance(records[8].values["quantity"], Decimal)
    assert records[8].values["quantity"] == Decimal("2.0")


def test_csv_blank_lines_ignored_and_line_numbers_preserved(tmp_path: Path) -> None:
    csv_path = tmp_path / "blanks.csv"
    csv_path.write_text(
        "product,quantity,unit_price\n"
        "Pen,1,1.20\n"
        "\n"
        "   \n"
        "\t\n"
        "Notebook,2,3.50\n",
        encoding="utf-8",
    )
    records = CsvSalesReader().read(str(csv_path))
    assert [r.location for r in records] == ["line 2", "line 6"]


@pytest.mark.parametrize(
    "raw_bytes",
    [
        pytest.param(b"\xef\xbb\xbf", id="bom-only"),
        pytest.param(b"\nproduct,quantity,unit_price\nPen,1,1.00\n", id="blank-first-line"),
        pytest.param(b"   \nproduct,quantity,unit_price\n", id="spaces-first-line"),
        pytest.param(b"product,quantity,unit_price,quantity\nPen,1,1.00,2\n", id="duplicate-required-column"),
        pytest.param(b"product,quantity,unit_price\nPen\x00,1,1.00\n", id="nul-byte-csv-error"),
        pytest.param(b'product,quantity,unit_price\n"Pen"x,1,1.00\n', id="malformed-quoting-csv-error"),
    ],
)
def test_csv_malformed_edge_cases(tmp_path: Path, raw_bytes: bytes) -> None:
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_bytes(raw_bytes)
    with pytest.raises(MalformedFileError):
        CsvSalesReader().read(str(bad_csv))


def test_json_rejects_nan_and_infinity(tmp_path: Path) -> None:
    nan_json = tmp_path / "nan.json"
    nan_json.write_text('[{"product":"Pen","quantity":1,"unit_price":NaN}]', encoding="utf-8")
    with pytest.raises(MalformedFileError):
        JsonSalesReader().read(str(nan_json))


def test_json_deeply_nested_raises_malformed_file_error(tmp_path: Path) -> None:
    deep_json = tmp_path / "deep.json"
    deep_json.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
    with pytest.raises(MalformedFileError):
        JsonSalesReader().read(str(deep_json))


def test_readers_do_not_validate_field_values(tmp_path: Path) -> None:
    csv_path = tmp_path / "unvalidated.csv"
    csv_path.write_text("product,quantity,unit_price\n,-5,abc\n", encoding="utf-8")
    records = CsvSalesReader().read(str(csv_path))
    assert records == [
        RawRecord(
            source=str(csv_path),
            location="line 2",
            values={"product": "", "quantity": "-5", "unit_price": "abc"},
        )
    ]


def test_reader_factory_allows_custom_strategy_registration() -> None:
    class StubReader(SalesReader):
        def read(self, path: str) -> list[RawRecord]:
            return []

    stub = StubReader()
    factory = ReaderFactory({".tsv": stub})
    assert factory.reader_for("data.TSV") is stub


def test_tsv_reader_handles_unquoted_commas_and_quoted_tabs(tmp_path: Path) -> None:
    tsv_path = tmp_path / "custom.tsv"
    tsv_path.write_text(
        "product\tquantity\tunit_price\n"
        "Stapler, heavy duty\t1\t7.95\n"
        '"Pen\tBlue"\t2\t1.20\n',
        encoding="utf-8",
    )
    records = TsvSalesReader().read(str(tsv_path))
    assert records == [
        RawRecord(
            source=str(tsv_path),
            location="line 2",
            values={"product": "Stapler, heavy duty", "quantity": "1", "unit_price": "7.95"},
        ),
        RawRecord(
            source=str(tsv_path),
            location="line 3",
            values={"product": "Pen\tBlue", "quantity": "2", "unit_price": "1.20"},
        ),
    ]
