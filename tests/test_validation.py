"""Tests for models, errors, and record validation (step 2, R-04 to R-06, §7.1)."""

from __future__ import annotations

from decimal import Decimal

import pytest

from sales_analyser.errors import (
    InputFileError,
    MalformedFileError,
    OutputError,
    SalesAnalyserError,
    UnreadableFileError,
    UnsupportedFormatError,
)
from sales_analyser.models import (
    AnalysisResult,
    InvalidRecord,
    ProductSummary,
    RawRecord,
    SaleRecord,
)
from sales_analyser.validation import validate_record


def _base_values(**overrides: object) -> dict[str, object]:
    values: dict[str, object] = {
        "product": "Pen",
        "quantity": "1",
        "unit_price": "1.00",
    }
    values.update(overrides)
    return values


# One parametrised case per row of requirements.md §7.1 (26 rows).
SECTION_7_1_CASES = [
    pytest.param(
        [_base_values(product="Pen")],
        True,
        [SaleRecord(product="Pen", quantity=1, unit_price=Decimal("1.00"))],
        id="row-01-product-plain",
    ),
    pytest.param(
        [_base_values(product="  Pen  ")],
        True,
        [SaleRecord(product="Pen", quantity=1, unit_price=Decimal("1.00"))],
        id="row-02-product-trimmed",
    ),
    pytest.param(
        [_base_values(product="Stapler, heavy duty")],
        True,
        [SaleRecord(product="Stapler, heavy duty", quantity=1, unit_price=Decimal("1.00"))],
        id="row-03-product-comma",
    ),
    pytest.param(
        [_base_values(product="Bolígrafo")],
        True,
        [SaleRecord(product="Bolígrafo", quantity=1, unit_price=Decimal("1.00"))],
        id="row-04-product-non-ascii",
    ),
    pytest.param(
        [_base_values(product=""), _base_values(product="   ")],
        False,
        ["product", "empty"],
        id="row-05-product-empty",
    ),
    pytest.param(
        [_base_values(product=42)],
        False,
        ["product", "text"],
        id="row-06-product-json-number",
    ),
    pytest.param(
        [
            _base_values(quantity="3"),
            _base_values(quantity="03"),
            _base_values(quantity=" 3 "),
        ],
        True,
        [
            SaleRecord(product="Pen", quantity=3, unit_price=Decimal("1.00")),
            SaleRecord(product="Pen", quantity=3, unit_price=Decimal("1.00")),
            SaleRecord(product="Pen", quantity=3, unit_price=Decimal("1.00")),
        ],
        id="row-07-quantity-csv-strings",
    ),
    pytest.param(
        [_base_values(quantity=3), _base_values(quantity="3")],
        True,
        [
            SaleRecord(product="Pen", quantity=3, unit_price=Decimal("1.00")),
            SaleRecord(product="Pen", quantity=3, unit_price=Decimal("1.00")),
        ],
        id="row-08-quantity-json-int-and-str",
    ),
    pytest.param(
        [
            _base_values(quantity="0"),
            _base_values(quantity="-2"),
            _base_values(quantity=0),
            _base_values(quantity=-2),
        ],
        False,
        ["quantity", "at least 1"],
        id="row-09-quantity-zero-or-negative",
    ),
    pytest.param(
        [_base_values(quantity="1000000"), _base_values(quantity=1000000)],
        True,
        [
            SaleRecord(product="Pen", quantity=1000000, unit_price=Decimal("1.00")),
            SaleRecord(product="Pen", quantity=1000000, unit_price=Decimal("1.00")),
        ],
        id="row-10-quantity-max-valid",
    ),
    pytest.param(
        [
            _base_values(quantity="1000001"),
            _base_values(quantity=1000001),
            _base_values(quantity="1" + "0" * 39),
            _base_values(quantity=10**39),
        ],
        False,
        ["quantity", "at most 1000000"],
        id="row-11-quantity-above-max",
    ),
    pytest.param(
        [_base_values(quantity="2.5"), _base_values(quantity=Decimal("2.0"))],
        False,
        ["quantity", "decimal"],
        id="row-12-quantity-decimal-point",
    ),
    pytest.param(
        [_base_values(quantity="abc"), _base_values(quantity="")],
        False,
        ["quantity", "whole number"],
        id="row-13-quantity-non-numeric-or-empty",
    ),
    pytest.param(
        [_base_values(quantity=True), _base_values(quantity=None)],
        False,
        ["quantity", "whole number"],
        id="row-14-quantity-json-bool-null",
    ),
    pytest.param(
        [
            _base_values(unit_price="1.20"),
            _base_values(unit_price="7.95"),
            _base_values(unit_price="0.5"),
            _base_values(unit_price="3"),
            _base_values(unit_price="0"),
            _base_values(unit_price="03.50"),
        ],
        True,
        [
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("1.20")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("7.95")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("0.50")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("3.00")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("0.00")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("3.50")),
        ],
        id="row-15-unit-price-valid-strings",
    ),
    pytest.param(
        [
            _base_values(unit_price=Decimal("1.20")),
            _base_values(unit_price="1.20"),
        ],
        True,
        [
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("1.20")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("1.20")),
        ],
        id="row-16-unit-price-json-decimal-and-str",
    ),
    pytest.param(
        [
            _base_values(unit_price=Decimal("1.200")),
            _base_values(unit_price=Decimal("1E+3")),
        ],
        False,
        ["unit_price"],
        id="row-17-unit-price-json-three-decimals-or-exponent",
    ),
    pytest.param(
        [
            _base_values(unit_price="-7.95"),
            _base_values(unit_price=Decimal("-7.95")),
        ],
        False,
        ["unit_price", "at least 0"],
        id="row-18-unit-price-negative",
    ),
    pytest.param(
        [
            _base_values(unit_price="+1.20"),
            _base_values(unit_price="-0"),
            _base_values(unit_price=Decimal("-0")),
        ],
        False,
        ["unit_price", "not a plain decimal amount"],
        id="row-19-unit-price-explicit-signs",
    ),
    pytest.param(
        [
            _base_values(unit_price="999999.99"),
            _base_values(unit_price=Decimal("999999.99")),
        ],
        True,
        [
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("999999.99")),
            SaleRecord(product="Pen", quantity=1, unit_price=Decimal("999999.99")),
        ],
        id="row-20-unit-price-max-valid",
    ),
    pytest.param(
        [
            _base_values(unit_price="1000000.00"),
            _base_values(unit_price=Decimal("1000000.00")),
            _base_values(unit_price="1234567890123456789012345678.99"),
            _base_values(unit_price=Decimal("1234567890123456789012345678.99")),
        ],
        False,
        ["unit_price", "at most 999999.99"],
        id="row-21-unit-price-above-max",
    ),
    pytest.param(
        [_base_values(unit_price="2.255")],
        False,
        ["unit_price", "two decimals"],
        id="row-22-unit-price-three-decimals-str",
    ),
    pytest.param(
        [_base_values(unit_price="1,20")],
        False,
        ["unit_price", "not a plain decimal amount"],
        id="row-23-unit-price-decimal-comma",
    ),
    pytest.param(
        [
            _base_values(unit_price="€1.20"),
            _base_values(unit_price="1e3"),
            _base_values(unit_price="abc"),
            _base_values(unit_price=""),
        ],
        False,
        ["unit_price", "not a plain decimal amount"],
        id="row-24-unit-price-currency-exponent-text-empty",
    ),
    pytest.param(
        [_base_values(unit_price=True), _base_values(unit_price=None)],
        False,
        ["unit_price", "not a plain decimal amount"],
        id="row-25-unit-price-json-bool-null",
    ),
    pytest.param(
        [
            {"quantity": 1, "unit_price": "1.00"},
            {"product": "Pen", "unit_price": "1.00"},
            {"product": "Pen", "quantity": 1},
        ],
        False,
        ["missing"],
        id="row-26-missing-field-or-key",
    ),
]


@pytest.mark.parametrize(("inputs", "is_valid", "expected"), SECTION_7_1_CASES)
def test_section_7_1_field_validation(
    inputs: list[dict[str, object]],
    is_valid: bool,
    expected: object,
) -> None:
    if is_valid:
        assert isinstance(expected, list)
        for values, expected_record in zip(inputs, expected, strict=True):
            result = validate_record(RawRecord(source="sales.csv", location="line 2", values=values))
            assert result == expected_record
            assert isinstance(result, SaleRecord)
            assert isinstance(result.unit_price, Decimal)
    else:
        assert isinstance(expected, list)
        for values in inputs:
            result = validate_record(RawRecord(source="sales.json", location="record 1", values=values))
            assert isinstance(result, InvalidRecord)
            assert result.source == "sales.json"
            assert result.location == "record 1"
            for fragment in expected:
                assert fragment in result.reason.lower()


def test_missing_field_names_the_specific_field() -> None:
    missing_unit_price = validate_record(
        RawRecord(source="sales.json", location="record 6", values={"product": "Marker", "quantity": 3})
    )
    assert isinstance(missing_unit_price, InvalidRecord)
    assert "unit_price" in missing_unit_price.reason
    assert "missing" in missing_unit_price.reason

    missing_quantity = validate_record(
        RawRecord(source="sales.json", location="record 2", values={"product": "Marker", "unit_price": "1.00"})
    )
    assert isinstance(missing_quantity, InvalidRecord)
    assert "quantity" in missing_quantity.reason

    missing_product = validate_record(
        RawRecord(source="sales.json", location="record 3", values={"quantity": 1, "unit_price": "1.00"})
    )
    assert isinstance(missing_product, InvalidRecord)
    assert "product" in missing_product.reason


@pytest.mark.parametrize("problem", ["wrong number of fields", "not an object"])
def test_raw_record_with_problem_becomes_invalid_record(problem: str) -> None:
    raw = RawRecord(source="sales.csv", location="line 12", values=None, problem=problem)
    result = validate_record(raw)
    assert result == InvalidRecord(source="sales.csv", location="line 12", reason=problem)


def test_multiple_invalid_fields_report_first_in_order() -> None:
    raw = RawRecord(
        source="sales.csv",
        location="line 4",
        values={"product": "", "quantity": "0", "unit_price": "-1.00"},
    )
    result = validate_record(raw)
    assert isinstance(result, InvalidRecord)
    assert "product" in result.reason

    raw_qty_first = RawRecord(
        source="sales.csv",
        location="line 5",
        values={"product": "Pen", "quantity": "0", "unit_price": "-1.00"},
    )
    result_qty = validate_record(raw_qty_first)
    assert isinstance(result_qty, InvalidRecord)
    assert "quantity" in result_qty.reason


def test_analysis_result_properties() -> None:
    result = AnalysisResult(
        products=[
            ProductSummary(product="Notebook", quantity=5, revenue=Decimal("17.50")),
            ProductSummary(product="Pen", quantity=13, revenue=Decimal("15.60")),
            ProductSummary(product="Stapler, heavy duty", quantity=1, revenue=Decimal("7.95")),
        ],
        invalid_records=[InvalidRecord(source="a.csv", location="line 2", reason="product is empty")],
        records_read=6,
        files_read=1,
    )
    assert result.records_valid == 5
    assert result.total_quantity == 19
    assert result.total_revenue == Decimal("41.05")

    empty = AnalysisResult(products=[], invalid_records=[], records_read=0, files_read=1)
    assert empty.records_valid == 0
    assert empty.total_quantity == 0
    assert empty.total_revenue == Decimal("0.00")


def test_error_hierarchy_and_messages() -> None:
    unreadable = UnreadableFileError("missing.csv", "no such file")
    unsupported = UnsupportedFormatError("sales.xml", "unsupported extension '.xml'")
    malformed = MalformedFileError("bad.json", "invalid JSON")
    output_err = OutputError("out/dir", "permission denied")

    assert isinstance(unreadable, InputFileError)
    assert isinstance(unsupported, InputFileError)
    assert isinstance(malformed, InputFileError)
    assert isinstance(unreadable, SalesAnalyserError)
    assert isinstance(output_err, SalesAnalyserError)
    assert str(unreadable) == "missing.csv: no such file"
    assert str(output_err) == "out/dir: permission denied"


@pytest.mark.parametrize(
    "amount",
    [
        pytest.param("1234567890123456789012345678.99", id="csv-text-31-digits"),
        pytest.param(Decimal("1234567890123456789012345678.99"), id="json-decimal-31-digits"),
    ],
)
def test_thirty_one_digit_unit_price_rejected_without_crash(amount: object) -> None:
    result = validate_record(
        RawRecord(source="sales.csv", location="line 2", values=_base_values(unit_price=amount))
    )
    assert isinstance(result, InvalidRecord)
    assert "unit_price" in result.reason
    assert "999999.99" in result.reason
