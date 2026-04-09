"""Input validation utilities shared across problems."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from optkit.exceptions import InputValidationError


def _path(context: str, field: str) -> str:
    return f"{context}.{field}" if context else field


def require_keys(payload: Mapping[str, Any], required: Sequence[str], context: str) -> None:
    """Validate that a mapping contains a set of required keys."""

    missing = [key for key in required if key not in payload]
    if missing:
        raise InputValidationError(f"Missing required field(s) in {context}: {', '.join(missing)}")


def ensure_mapping(value: Any, context: str) -> Mapping[str, Any]:
    """Validate that a value is a mapping."""

    if not isinstance(value, Mapping):
        raise InputValidationError(f"{context} must be an object.")
    return value


def ensure_list(value: Any, context: str) -> list[Any]:
    """Validate that a value is a list."""

    if not isinstance(value, list):
        raise InputValidationError(f"{context} must be a list.")
    return value


def ensure_string(value: Any, context: str) -> str:
    """Validate that a value is a non-empty string."""

    if not isinstance(value, str) or not value.strip():
        raise InputValidationError(f"{context} must be a non-empty string.")
    return value.strip()


def ensure_number(
    value: Any,
    context: str,
    *,
    minimum: float | None = None,
    maximum: float | None = None,
) -> float:
    """Validate that a value is numeric and optionally bounded."""

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputValidationError(f"{context} must be a number.")
    numeric = float(value)
    if minimum is not None and numeric < minimum:
        raise InputValidationError(f"{context} must be >= {minimum}.")
    if maximum is not None and numeric > maximum:
        raise InputValidationError(f"{context} must be <= {maximum}.")
    return numeric


def ensure_non_negative_number(value: Any, context: str) -> float:
    """Validate that a value is numeric and non-negative."""

    return ensure_number(value, context, minimum=0.0)


def ensure_integer(value: Any, context: str, *, minimum: int | None = None) -> int:
    """Validate that a value is an integer and optionally bounded."""

    if isinstance(value, bool) or not isinstance(value, int):
        raise InputValidationError(f"{context} must be an integer.")
    if minimum is not None and value < minimum:
        raise InputValidationError(f"{context} must be >= {minimum}.")
    return int(value)


def validate_bounds(lower: float, upper: float, context: str) -> None:
    """Validate that numeric bounds are ordered correctly."""

    if lower > upper:
        raise InputValidationError(
            f"{context} has invalid bounds: lower bound cannot exceed upper bound."
        )
