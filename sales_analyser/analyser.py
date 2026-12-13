"""Pipeline orchestrator for reading, validating, and summarising sales files."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

from sales_analyser.aggregation import summarise
from sales_analyser.errors import UnreadableFileError
from sales_analyser.models import AnalysisResult, InvalidRecord, RawRecord, SaleRecord
from sales_analyser.readers import ReaderFactory
from sales_analyser.validation import validate_record


def _check_existing_file(path: str) -> None:
    """Verify the input path exists and is a regular file before extension checks."""
    file_path = Path(path)
    if file_path.is_dir():
        raise UnreadableFileError(path, "cannot read: path is a folder")
    if not file_path.is_file():
        raise UnreadableFileError(path, "cannot read: file does not exist")


class SalesAnalyser:
    """Read every input file first, then validate records and summarise products."""

    def __init__(
        self,
        reader_factory: ReaderFactory,
        path_checker: Callable[[str], None] | None = None,
    ) -> None:
        self._reader_factory = reader_factory
        self._check_path = path_checker or _check_existing_file

    def analyse(self, paths: Sequence[str]) -> AnalysisResult:
        """Analyse one or more sales files atomically before any output is produced."""
        raw_records: list[RawRecord] = []
        for path in paths:
            self._check_path(path)
            reader = self._reader_factory.reader_for(path)
            raw_records.extend(reader.read(path))

        valid_records: list[SaleRecord] = []
        invalid_records: list[InvalidRecord] = []
        for raw in raw_records:
            outcome = validate_record(raw)
            if isinstance(outcome, InvalidRecord):
                invalid_records.append(outcome)
            else:
                valid_records.append(outcome)

        products = summarise(valid_records)
        return AnalysisResult(
            products=products,
            invalid_records=invalid_records,
            records_read=len(raw_records),
            files_read=len(paths),
        )
