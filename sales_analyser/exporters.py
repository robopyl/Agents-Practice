"""Summary exporters and output directory preparation (R-09 to R-11, R-13)."""

from __future__ import annotations

import csv
import json
from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path

from sales_analyser.errors import OutputError
from sales_analyser.models import AnalysisResult


def _format_money(amount: Decimal) -> str:
    """Format a Decimal monetary amount with exactly two decimal places."""
    return f"{amount.quantize(Decimal('0.01')):.2f}"


def prepare_output_dir(output_dir: Path) -> None:
    """Create the output directory and any missing parents, raising OutputError on failure."""
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise OutputError(str(output_dir), f"cannot create output directory: {exc}") from exc


class SummaryExporter(ABC):
    """Strategy interface for writing an AnalysisResult summary file."""

    file_name: str

    @abstractmethod
    def export(self, result: AnalysisResult, output_dir: Path) -> Path:
        """Write one summary file inside output_dir and return its path."""


class CsvSummaryExporter(SummaryExporter):
    """Write product summaries as UTF-8 CSV without BOM (R-09)."""

    file_name = "summary.csv"

    def export(self, result: AnalysisResult, output_dir: Path) -> Path:
        target = output_dir / self.file_name
        try:
            with target.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle, lineterminator="\n")
                writer.writerow(["product", "quantity", "revenue"])
                for item in result.products:
                    writer.writerow([item.product, item.quantity, _format_money(item.revenue)])
        except OSError as exc:
            raise OutputError(str(target), f"cannot write summary file: {exc}") from exc
        return target


class JsonSummaryExporter(SummaryExporter):
    """Write product summaries, totals, and record counts as UTF-8 JSON (R-10)."""

    file_name = "summary.json"

    def export(self, result: AnalysisResult, output_dir: Path) -> Path:
        target = output_dir / self.file_name
        payload = {
            "products": [
                {
                    "product": item.product,
                    "quantity": item.quantity,
                    "revenue": _format_money(item.revenue),
                }
                for item in result.products
            ],
            "totals": {
                "quantity": result.total_quantity,
                "revenue": _format_money(result.total_revenue),
            },
            "records": {
                "read": result.records_read,
                "valid": result.records_valid,
                "invalid": len(result.invalid_records),
            },
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        try:
            target.write_text(text, encoding="utf-8")
        except OSError as exc:
            raise OutputError(str(target), f"cannot write summary file: {exc}") from exc
        return target


_EXPORTERS: dict[str, tuple[type[SummaryExporter], ...]] = {
    "csv": (CsvSummaryExporter,),
    "json": (JsonSummaryExporter,),
    "both": (CsvSummaryExporter, JsonSummaryExporter),
}


def exporters_for(choice: str) -> list[SummaryExporter]:
    """Return the selected summary exporters (CSV first when 'both' is chosen)."""
    exporter_classes = _EXPORTERS.get(choice)
    if exporter_classes is None:
        raise ValueError(f"unsupported output format: {choice}")
    return [cls() for cls in exporter_classes]
