"""Base abstractions for solver implementations."""

from __future__ import annotations

from abc import ABC, abstractmethod

from optkit.models import SolveResult
from optkit.problems import Problem


class Solver(ABC):
    """Abstract base class for all solver backends."""

    name: str

    @abstractmethod
    def supports(self, problem: Problem) -> bool:
        """Return whether the solver can handle the given problem instance."""

    @abstractmethod
    def solve(self, problem: Problem, *, verbose: bool = False) -> SolveResult:
        """Solve the given problem instance and return a structured result."""
