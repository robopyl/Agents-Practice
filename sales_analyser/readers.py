"""Input readers and reader factory for CSV, JSON, and TSV sales files (R-01 to R-03, R-13, R-20)."""

from __future__ import annotations

import csv
import io
import json
from abc import ABC, abstractmethod
from decimal import Decimal
from pathlib import Path

from sales_analyser.errors import (
    MalformedFileError,
    UnreadableFileError,
    UnsupportedFormatError,
)
from sales_analyser.models import RawRecord

_REQUIRED_COLUMNS = ("product", "quantity", "unit_price")


def _read_utf8_text(path: str) -> str:
    """Read an input file as UTF-8 text (accepting an optional BOM)."""
    file_path = Path(path)
    if file_path.is_dir():
        raise UnreadableFileError(path, "cannot read: path is a folder")
    try:
        raw_bytes = file_path.read_bytes()
    except OSError as exc:
        raise UnreadableFileError(path, f"cannot read file: {exc}") from exc

    try:
        return raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise MalformedFileError(path, "file is not valid UTF-8") from exc


def _reject_json_constant(constant: str) -> object:
    raise ValueError(f"unsupported JSON constant: {constant}")


def _is_blank_delimited_row(row: list[str]) -> bool:
    return not row or (len(row) == 1 and row[0] != "" and not row[0].strip(" \t"))


def _read_delimited_records(
    path: str, *, delimiter: str, format_name: str
) -> list[RawRecord]:
    """Read UTF-8 delimited sales records (CSV or TSV) using RFC 4180 quoting."""
    text = _read_utf8_text(path)
    if not text:
        raise MalformedFileError(path, f"malformed {format_name}: empty file (no header)")
    if "\x00" in text:
        raise MalformedFileError(
            path, f"malformed {format_name}: line contains NUL character"
        )

    reader = csv.reader(
        io.StringIO(text, newline=""), delimiter=delimiter, strict=True
    )
    try:
        header_row = next(reader, None)
    except csv.Error as exc:
        raise MalformedFileError(path, f"malformed {format_name}: {exc}") from exc

    if header_row is None or _is_blank_delimited_row(header_row):
        raise MalformedFileError(
            path, f"malformed {format_name}: missing header on first line"
        )

    headers = [column.strip() for column in header_row]
    missing = [col for col in _REQUIRED_COLUMNS if col not in headers]
    if missing:
        raise MalformedFileError(
            path, f"missing required columns: {', '.join(missing)}"
        )

    duplicates = [col for col in _REQUIRED_COLUMNS if headers.count(col) > 1]
    if duplicates:
        raise MalformedFileError(
            path, f"duplicate required columns: {', '.join(duplicates)}"
        )

    column_indices = {col: headers.index(col) for col in _REQUIRED_COLUMNS}
    expected_width = len(headers)
    records: list[RawRecord] = []

    try:
        for row in reader:
            if _is_blank_delimited_row(row):
                continue
            location = f"line {reader.line_num}"
            if len(row) != expected_width:
                records.append(
                    RawRecord(
                        source=path,
                        location=location,
                        values=None,
                        problem="wrong number of fields",
                    )
                )
            else:
                values: dict[str, object] = {
                    col: row[idx] for col, idx in column_indices.items()
                }
                records.append(RawRecord(source=path, location=location, values=values))
    except csv.Error as exc:
        raise MalformedFileError(path, f"malformed {format_name}: {exc}") from exc

    return records


class SalesReader(ABC):
    """Strategy interface for reading raw sale records from a single file."""

    @abstractmethod
    def read(self, path: str) -> list[RawRecord]:
        """Return every record of the file in file order with its location.

        Raises UnreadableFileError or MalformedFileError. Never prints.
        """


class CsvSalesReader(SalesReader):
    """Reads sales records from a UTF-8 comma-separated CSV file."""

    def read(self, path: str) -> list[RawRecord]:
        return _read_delimited_records(path, delimiter=",", format_name="CSV")


class TsvSalesReader(SalesReader):
    """Reads sales records from a UTF-8 tab-separated TSV file (R-20)."""

    def read(self, path: str) -> list[RawRecord]:
        return _read_delimited_records(path, delimiter="\t", format_name="TSV")


class JsonSalesReader(SalesReader):
    """Reads sales records from a UTF-8 JSON array file."""

    def read(self, path: str) -> list[RawRecord]:
        text = _read_utf8_text(path)
        try:
            data = json.loads(
                text,
                parse_float=Decimal,
                parse_constant=_reject_json_constant,
            )
        except (json.JSONDecodeError, ValueError, RecursionError) as exc:
            raise MalformedFileError(path, f"invalid JSON: {exc}") from exc

        if not isinstance(data, list):
            raise MalformedFileError(
                path, "malformed JSON: top-level value must be an array"
            )

        records: list[RawRecord] = []
        for index, item in enumerate(data, start=1):
            location = f"record {index}"
            if not isinstance(item, dict):
                records.append(
                    RawRecord(
                        source=path,
                        location=location,
                        values=None,
                        problem="not an object",
                    )
                )
            else:
                records.append(
                    RawRecord(source=path, location=location, values=dict(item))
                )
        return records


class ReaderFactory:
    """Simple factory mapping lowercase file extensions to SalesReader strategies."""

    def __init__(self, readers_by_extension: dict[str, SalesReader]) -> None:
        self._readers = {
            ext.lower(): reader for ext, reader in readers_by_extension.items()
        }

    def reader_for(self, path: str) -> SalesReader:
        """Return the reader matching the file extension or raise UnsupportedFormatError."""
        extension = Path(path).suffix.lower()
        reader = self._readers.get(extension)
        if reader is None:
            ext_display = extension if extension else "(no extension)"
            supported = ", ".join(sorted(self._readers))
            raise UnsupportedFormatError(
                path,
                f"unsupported format '{ext_display}'; supported formats: {supported}",
            )
        return reader


def default_reader_factory() -> ReaderFactory:
    """Create the default ReaderFactory for CSV, JSON, and TSV files."""
    return ReaderFactory(
        {
            ".csv": CsvSalesReader(),
            ".json": JsonSalesReader(),
            ".tsv": TsvSalesReader(),
        }
    )
