"""Product-level aggregation for validated sale records (R-06 to R-08)."""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from sales_analyser.models import ProductSummary, SaleRecord

_TWO_DECIMALS = Decimal("0.01")


def summarise(records: Iterable[SaleRecord]) -> list[ProductSummary]:
    """Group valid sale records by trimmed product name and compute totals."""
    quantities: dict[str, int] = {}
    revenues: dict[str, Decimal] = {}

    for record in records:
        name = record.product.strip()
        line_revenue = (record.unit_price * record.quantity).quantize(_TWO_DECIMALS)
        quantities[name] = quantities.get(name, 0) + record.quantity
        revenues[name] = revenues.get(name, Decimal("0.00")) + line_revenue

    return [
        ProductSummary(product=name, quantity=quantities[name], revenue=revenues[name])
        for name in sorted(quantities)
    ]
