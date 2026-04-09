"""Base abstractions for optimization problems."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import Any, ClassVar, Self

import numpy as np
from numpy.typing import NDArray

from optkit.models import OptimizationSense


class Problem(ABC):
    """Abstract base class for all optimization problems."""

    name: ClassVar[str]
    sense: ClassVar[OptimizationSense]

    @classmethod
    @abstractmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> Self:
        """Construct a problem from a validated mapping."""

    @classmethod
    @abstractmethod
    def supported_solvers(cls) -> tuple[str, ...]:
        """Return the set of solver names that can handle the problem."""

    @abstractmethod
    def evaluate_solution(self, solution: Mapping[str, Any]) -> float:
        """Compute the objective value for a candidate solution."""

    @abstractmethod
    def describe_solution(self, solution: Mapping[str, Any]) -> str:
        """Return a compact human-readable summary of the solution."""

    @abstractmethod
    def constraint_violations(self, solution: Mapping[str, Any]) -> list[str]:
        """Return human-readable constraint violations for a candidate solution."""

    def is_feasible(self, solution: Mapping[str, Any]) -> bool:
        """Return whether the candidate solution satisfies all constraints."""

        return not self.constraint_violations(solution)


class ContinuousProblem(Problem):
    """Problem specialization for continuous SciPy-compatible problems."""

    @abstractmethod
    def bounds(self) -> list[tuple[float, float]]:
        """Return per-variable bounds."""

    @abstractmethod
    def initial_guess(self) -> NDArray[np.float64]:
        """Return an initial vector for optimization."""

    @abstractmethod
    def objective_from_vector(self, vector: NDArray[np.float64]) -> float:
        """Evaluate the native objective from a decision vector."""

    @abstractmethod
    def vector_to_solution(self, vector: NDArray[np.float64]) -> dict[str, Any]:
        """Convert a decision vector into a structured solution payload."""

    @abstractmethod
    def solution_to_vector(self, solution: Mapping[str, Any]) -> NDArray[np.float64]:
        """Convert a structured solution payload into a decision vector."""

    @abstractmethod
    def scipy_constraints(self) -> list[dict[str, Any]]:
        """Return constraints in SciPy minimize-compatible form."""
