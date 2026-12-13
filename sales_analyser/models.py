"""Data models passed between pipeline stages."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class RawRecord:
    """One unvalidated record read from an input file."""

    source: str
    location: str
    values: dict[str, object] | None
    problem: str | None = None


@dataclass(frozen=True)
class SaleRecord:
    """A validated sale record."""

    product: str
    quantity: int
    unit_price: Decimal


@dataclass(frozen=True)
class InvalidRecord:
    """A rejected record with its source location and rejection reason."""

    source: str
    location: str
    reason: str


@dataclass(frozen=True)
class ProductSummary:
    """Aggregated quantity and revenue for a single product."""

    product: str
    quantity: int
    revenue: Decimal


@dataclass(frozen=True)
class AnalysisResult:
    """Complete result of analysing one or more input files."""

    products: list[ProductSummary]
    invalid_records: list[InvalidRecord]
    records_read: int
    files_read: int

    @property
    def records_valid(self) -> int:
        """Number of valid records processed."""
        return self.records_read - len(self.invalid_records)

    @property
    def total_quantity(self) -> int:
        """Sum of quantities across all product summaries."""
        return sum(product.quantity for product in self.products)

    @property
    def total_revenue(self) -> Decimal:
        """Sum of revenues across all product summaries."""
        return sum((product.revenue for product in self.products), Decimal("0.00"))
