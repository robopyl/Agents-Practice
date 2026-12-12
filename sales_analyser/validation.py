"""Field-level validation rules for raw sale records (R-04 to R-06)."""

from __future__ import annotations

import re
from collections.abc import Callable
from decimal import Decimal
from typing import TypeVar

from sales_analyser.models import InvalidRecord, RawRecord, SaleRecord

_T = TypeVar("_T")

_TWO_DECIMALS = Decimal("0.01")
_PLAIN_DECIMAL_RE = re.compile(r"[0-9]+(?:\.[0-9]{1,2})?")
_DIGITS_RE = re.compile(r"[0-9]+")
_NEGATIVE_INT_RE = re.compile(r"-[0-9]+")
_DECIMAL_STR_RE = re.compile(r"[+-]?(?:[0-9]+\.[0-9]*|\.[0-9]+)")
_NEGATIVE_DECIMAL_RE = re.compile(r"-[0-9]+(?:\.[0-9]+)?")
_PLUS_DECIMAL_RE = re.compile(r"\+[0-9]+(?:\.[0-9]+)?")
_TOO_MANY_DECIMALS_RE = re.compile(r"[0-9]+\.[0-9]{3,}")


def _validate_product(value: object) -> tuple[str | None, str | None]:
    if not isinstance(value, str):
        return None, "product must be text"
    trimmed = value.strip()
    if not trimmed:
        return None, "product is empty"
    return trimmed, None


def _validate_quantity(value: object) -> tuple[int | None, str | None]:
    if isinstance(value, bool):
        return None, "quantity is not a whole number"
    if isinstance(value, int):
        if value < 1:
            return None, "quantity must be a whole number of at least 1"
        return value, None
    if isinstance(value, Decimal):
        return None, "quantity must be a whole number without decimal point"
    if isinstance(value, str):
        text = value.strip()
        if _DIGITS_RE.fullmatch(text):
            quantity = int(text)
            if quantity < 1:
                return None, "quantity must be a whole number of at least 1"
            return quantity, None
        if _NEGATIVE_INT_RE.fullmatch(text):
            return None, "quantity must be a whole number of at least 1"
        if _DECIMAL_STR_RE.fullmatch(text):
            return None, "quantity must be a whole number without decimal point"
        return None, "quantity is not a whole number"
    return None, "quantity is not a whole number"


def _validate_decimal_unit_price(value: Decimal) -> tuple[Decimal | None, str | None]:
    if not value.is_finite():
        return None, "unit_price is not a plain decimal amount"
    if value < 0:
        return None, "unit_price must be at least 0"
    if value.is_signed():
        return None, "unit_price is not a plain decimal amount (signs are not allowed)"
    exponent = value.as_tuple().exponent
    if not isinstance(exponent, int):
        return None, "unit_price is not a plain decimal amount"
    if exponent > 0:
        return None, "unit_price exponent is not allowed"
    if exponent < -2:
        return None, "unit_price has more than two decimals"
    return value.quantize(_TWO_DECIMALS), None


def _validate_unit_price(value: object) -> tuple[Decimal | None, str | None]:
    if isinstance(value, bool):
        return None, "unit_price is not a plain decimal amount"
    if isinstance(value, int):
        if value < 0:
            return None, "unit_price must be at least 0"
        return Decimal(value).quantize(_TWO_DECIMALS), None
    if isinstance(value, Decimal):
        return _validate_decimal_unit_price(value)
    if isinstance(value, str):
        text = value.strip()
        if _PLAIN_DECIMAL_RE.fullmatch(text):
            return Decimal(text).quantize(_TWO_DECIMALS), None
        if _NEGATIVE_DECIMAL_RE.fullmatch(text):
            if Decimal(text) < 0:
                return None, "unit_price must be at least 0"
            return None, "unit_price is not a plain decimal amount (signs are not allowed)"
        if _PLUS_DECIMAL_RE.fullmatch(text):
            return None, "unit_price is not a plain decimal amount (signs are not allowed)"
        if _TOO_MANY_DECIMALS_RE.fullmatch(text):
            return None, "unit_price has more than two decimals"
        return None, "unit_price is not a plain decimal amount"
    return None, "unit_price is not a plain decimal amount"


def _extract_field(
    raw: RawRecord,
    values: dict[str, object],
    field: str,
    validator: Callable[[object], tuple[_T | None, str | None]],
) -> _T | InvalidRecord:
    if field not in values:
        return InvalidRecord(source=raw.source, location=raw.location, reason=f"{field} is missing")
    parsed, error = validator(values[field])
    if error is not None or parsed is None:
        return InvalidRecord(source=raw.source, location=raw.location, reason=error or f"{field} is invalid")
    return parsed


def validate_record(raw: RawRecord) -> SaleRecord | InvalidRecord:
    """Validate one raw record and return a SaleRecord or InvalidRecord."""
    if raw.problem is not None:
        return InvalidRecord(source=raw.source, location=raw.location, reason=raw.problem)
    if raw.values is None:
        return InvalidRecord(source=raw.source, location=raw.location, reason="invalid record")

    product = _extract_field(raw, raw.values, "product", _validate_product)
    if isinstance(product, InvalidRecord):
        return product

    quantity = _extract_field(raw, raw.values, "quantity", _validate_quantity)
    if isinstance(quantity, InvalidRecord):
        return quantity

    unit_price = _extract_field(raw, raw.values, "unit_price", _validate_unit_price)
    if isinstance(unit_price, InvalidRecord):
        return unit_price

    return SaleRecord(product=product, quantity=quantity, unit_price=unit_price)
