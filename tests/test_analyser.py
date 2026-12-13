"""In-memory tests for SalesAnalyser (step 4, R-06 to R-08, R-13, R-14)."""

from __future__ import annotations

from decimal import Decimal

import pytest

import sales_analyser.analyser as analyser_module
from sales_analyser.analyser import SalesAnalyser
from sales_analyser.errors import (
    MalformedFileError,
    UnreadableFileError,
    UnsupportedFormatError,
)
from sales_analyser.models import InvalidRecord, ProductSummary, RawRecord
from sales_analyser.readers import ReaderFactory, SalesReader


class _FakeSalesReader(SalesReader):
    def __init__(self, responses: dict[str, list[RawRecord] | Exception]) -> None:
        self._responses = responses
        self.calls: list[str] = []

    def read(self, path: str) -> list[RawRecord]:
        self.calls.append(path)
        outcome = self._responses[path]
        if isinstance(outcome, Exception):
            raise outcome
        return list(outcome)


def _allow_all_paths(_path: str) -> None:
    return None


def test_analyser_combines_files_counts_records_and_preserves_invalid_order(
    capsys: pytest.CaptureFixture[str],
) -> None:
    fake_reader = _FakeSalesReader(
        {
            "memory/first.fake": [
                RawRecord(
                    "memory/first.fake",
                    "line 2",
                    {"product": " Pen ", "quantity": "2", "unit_price": "1.20"},
                ),
                RawRecord(
                    "memory/first.fake",
                    "line 3",
                    {"product": "Notebook", "quantity": "0", "unit_price": "3.50"},
                ),
            ],
            "memory/second.fake": [
                RawRecord(
                    "memory/second.fake",
                    "record 1",
                    {"product": "Pen", "quantity": 3, "unit_price": Decimal("1.00")},
                ),
                RawRecord(
                    "memory/second.fake",
                    "record 2",
                    None,
                    problem="not an object",
                ),
            ],
        }
    )
    factory = ReaderFactory({".fake": fake_reader})
    analyser = SalesAnalyser(factory, path_checker=_allow_all_paths)

    result = analyser.analyse(["memory/first.fake", "memory/second.fake"])

    assert fake_reader.calls == ["memory/first.fake", "memory/second.fake"]
    assert result.files_read == 2
    assert result.records_read == 4
    assert result.records_valid == 2
    assert result.total_quantity == 5
    assert result.total_revenue == Decimal("5.40")
    assert result.products == [ProductSummary("Pen", 5, Decimal("5.40"))]
    assert result.invalid_records == [
        InvalidRecord(
            "memory/first.fake",
            "line 3",
            "quantity must be a whole number of at least 1",
        ),
        InvalidRecord("memory/second.fake", "record 2", "not an object"),
    ]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_analyser_all_invalid_or_empty_returns_zero_totals() -> None:
    fake_reader = _FakeSalesReader(
        {
            "memory/only_bad.fake": [
                RawRecord("memory/only_bad.fake", "line 2", None, problem="wrong number of fields")
            ]
        }
    )
    analyser = SalesAnalyser(ReaderFactory({".fake": fake_reader}), path_checker=_allow_all_paths)

    result = analyser.analyse(["memory/only_bad.fake"])

    assert result.products == []
    assert result.files_read == 1
    assert result.records_read == 1
    assert result.records_valid == 0
    assert result.total_quantity == 0
    assert result.total_revenue == Decimal("0.00")


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(MalformedFileError("memory/bad.fake", "malformed"), id="malformed"),
        pytest.param(UnreadableFileError("memory/bad.fake", "unreadable"), id="unreadable"),
    ],
)
def test_analyser_reads_all_files_before_validating_when_second_file_fails(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
) -> None:
    validate_called = False

    def _spy_validate(raw: RawRecord) -> object:
        nonlocal validate_called
        validate_called = True
        return raw

    monkeypatch.setattr(analyser_module, "validate_record", _spy_validate)

    fake_reader = _FakeSalesReader(
        {
            "memory/good.fake": [
                RawRecord(
                    "memory/good.fake",
                    "line 2",
                    {"product": "Pen", "quantity": "1", "unit_price": "1.20"},
                )
            ],
            "memory/bad.fake": error,
        }
    )
    analyser = SalesAnalyser(ReaderFactory({".fake": fake_reader}), path_checker=_allow_all_paths)

    with pytest.raises(type(error)):
        analyser.analyse(["memory/good.fake", "memory/bad.fake"])

    assert validate_called is False


def test_analyser_raises_unsupported_format_before_validating(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    validate_called = False

    def _spy_validate(raw: RawRecord) -> object:
        nonlocal validate_called
        validate_called = True
        return raw

    monkeypatch.setattr(analyser_module, "validate_record", _spy_validate)

    fake_reader = _FakeSalesReader(
        {
            "memory/good.fake": [
                RawRecord(
                    "memory/good.fake",
                    "line 2",
                    {"product": "Pen", "quantity": "1", "unit_price": "1.20"},
                )
            ]
        }
    )
    analyser = SalesAnalyser(ReaderFactory({".fake": fake_reader}), path_checker=_allow_all_paths)

    with pytest.raises(UnsupportedFormatError):
        analyser.analyse(["memory/good.fake", "memory/wrong.xml"])

    assert validate_called is False


def test_analyser_checks_existence_and_folder_before_extension_dispatch() -> None:
    analyser = SalesAnalyser(ReaderFactory({}))

    with pytest.raises(UnreadableFileError, match="folder"):
        analyser.analyse(["."])

    with pytest.raises(UnreadableFileError, match="does not exist"):
        analyser.analyse(["definitely_missing_input.xml"])
