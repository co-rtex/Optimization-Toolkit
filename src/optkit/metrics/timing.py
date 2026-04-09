"""Runtime measurement helpers."""

from __future__ import annotations

from collections.abc import Callable
from time import perf_counter
from typing import TypeVar

T = TypeVar("T")


def measure_runtime(operation: Callable[[], T]) -> tuple[T, float]:
    """Execute an operation and return its result alongside elapsed time."""

    start = perf_counter()
    result = operation()
    elapsed = perf_counter() - start
    return result, elapsed
