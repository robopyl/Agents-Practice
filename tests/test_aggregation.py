"""Tests for product aggregation (step 4, R-06 to R-08)."""

from __future__ import annotations

from decimal import Decimal

from sales_analyser.aggregation import summarise
from sales_analyser.models import ProductSummary, SaleRecord


def test_summarise_ae01_totals() -> None:
    records = [
        SaleRecord("Pen", 10, Decimal("1.20")),
        SaleRecord("Notebook", 2, Decimal("3.50")),
        SaleRecord("Pen", 3, Decimal("1.20")),
        SaleRecord("Stapler, heavy duty", 1, Decimal("7.95")),
        SaleRecord("Notebook", 3, Decimal("3.50")),
    ]
    assert summarise(records) == [
        ProductSummary("Notebook", 5, Decimal("17.50")),
        ProductSummary("Pen", 13, Decimal("15.60")),
        ProductSummary("Stapler, heavy duty", 1, Decimal("7.95")),
    ]


def test_summarise_ae03_different_prices_for_same_product() -> None:
    records = [
        SaleRecord("Pen", 10, Decimal("1.20")),
        SaleRecord("Notebook", 2, Decimal("3.50")),
        SaleRecord("Pen", 3, Decimal("1.20")),
        SaleRecord("Stapler, heavy duty", 1, Decimal("7.95")),
        SaleRecord("Notebook", 3, Decimal("3.50")),
        SaleRecord("Pen", 5, Decimal("1.00")),
        SaleRecord("Marker", 4, Decimal("2.25")),
    ]
    assert summarise(records) == [
        ProductSummary("Marker", 4, Decimal("9.00")),
        ProductSummary("Notebook", 5, Decimal("17.50")),
        ProductSummary("Pen", 18, Decimal("20.60")),
        ProductSummary("Stapler, heavy duty", 1, Decimal("7.95")),
    ]


def test_summarise_ae04_and_case_sensitive_trimmed_unicode_order() -> None:
    records = [
        SaleRecord("Pen", 10, Decimal("1.20")),
        SaleRecord(" Pen ", 2, Decimal("1.20")),
        SaleRecord("pen", 1, Decimal("1.20")),
        SaleRecord("Marker", 2, Decimal("2.25")),
        SaleRecord("Notebook", 1, Decimal("3.50")),
    ]
    result = summarise(records)
    assert [item.product for item in result] == ["Marker", "Notebook", "Pen", "pen"]
    assert result == [
        ProductSummary("Marker", 2, Decimal("4.50")),
        ProductSummary("Notebook", 1, Decimal("3.50")),
        ProductSummary("Pen", 12, Decimal("14.40")),
        ProductSummary("pen", 1, Decimal("1.20")),
    ]


def test_summarise_zero_records_returns_empty_list() -> None:
    assert summarise([]) == []
