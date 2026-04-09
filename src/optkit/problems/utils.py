"""Shared utilities for concrete problem implementations."""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

from optkit.exceptions import InputValidationError


def fill_to_total(
    total: float,
    lower_bounds: NDArray[np.float64],
    upper_bounds: NDArray[np.float64],
) -> NDArray[np.float64]:
    """Create a feasible vector that respects bounds and sums to a target total."""

    if float(np.sum(lower_bounds)) - total > 1e-9:
        raise InputValidationError("Lower bounds exceed the available total.")
    if total - float(np.sum(upper_bounds)) > 1e-9:
        raise InputValidationError("Upper bounds do not provide enough capacity for the total.")

    vector = lower_bounds.astype(float).copy()
    remaining = total - float(np.sum(vector))
    capacity = upper_bounds - vector
    if remaining <= 1e-9:
        return vector

    positive_capacity = np.where(capacity > 1e-9)[0]
    if positive_capacity.size == 0:
        return vector

    weights = capacity[positive_capacity] / float(np.sum(capacity[positive_capacity]))
    vector[positive_capacity] += weights * remaining

    for index in positive_capacity:
        if vector[index] > upper_bounds[index]:
            overflow = vector[index] - upper_bounds[index]
            vector[index] = upper_bounds[index]
            remaining = overflow
            for candidate in positive_capacity:
                spare = upper_bounds[candidate] - vector[candidate]
                if spare <= 1e-9:
                    continue
                transfer = min(spare, remaining)
                vector[candidate] += transfer
                remaining -= transfer
                if remaining <= 1e-9:
                    break
    return vector
