"""Shared result models used throughout the framework."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

OptimizationSense = Literal["maximize", "minimize"]


@dataclass(slots=True)
class SolveResult:
    """Represents the outcome of a single solver run."""

    solver_name: str
    problem_name: str
    objective_value: float
    feasible: bool
    runtime_seconds: float
    solution: dict[str, Any]
    metadata: dict[str, Any] = field(default_factory=dict)
    violations: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the result."""

        return {
            "solver_name": self.solver_name,
            "problem_name": self.problem_name,
            "objective_value": self.objective_value,
            "feasible": self.feasible,
            "runtime_seconds": self.runtime_seconds,
            "solution": self.solution,
            "metadata": self.metadata,
            "violations": self.violations,
        }


@dataclass(slots=True)
class SolverFailure:
    """Represents a solver attempt that failed during comparison."""

    solver_name: str
    problem_name: str
    runtime_seconds: float
    error_type: str
    error_message: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the failure."""

        return {
            "solver_name": self.solver_name,
            "problem_name": self.problem_name,
            "runtime_seconds": self.runtime_seconds,
            "error_type": self.error_type,
            "error_message": self.error_message,
            "metadata": self.metadata,
        }


@dataclass(slots=True)
class ComparisonReport:
    """Aggregates multiple solver results for the same problem instance."""

    problem_name: str
    sense: OptimizationSense
    results: list[SolveResult]
    failures: list[SolverFailure] = field(default_factory=list)

    def best_result(self) -> SolveResult | None:
        """Return the best feasible result according to the problem's sense."""

        feasible_results = [result for result in self.results if result.feasible]
        if not feasible_results:
            return None
        reverse = self.sense == "maximize"
        return sorted(feasible_results, key=lambda item: item.objective_value, reverse=reverse)[0]

    def best_attempt(self) -> SolveResult | None:
        """Return the best result regardless of feasibility."""

        if not self.results:
            return None
        reverse = self.sense == "maximize"
        return sorted(self.results, key=lambda item: item.objective_value, reverse=reverse)[0]

    def has_successes(self) -> bool:
        """Return whether at least one solver produced a result."""

        return bool(self.results)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation of the comparison report."""

        best = self.best_result()
        best_attempt = self.best_attempt()
        return {
            "problem_name": self.problem_name,
            "sense": self.sense,
            "best_result": best.to_dict() if best is not None else None,
            "best_attempt": best_attempt.to_dict() if best_attempt is not None else None,
            "successful_solver_count": len(self.results),
            "failure_count": len(self.failures),
            "all_solvers_failed": not self.results,
            "results": [result.to_dict() for result in self.results],
            "failures": [failure.to_dict() for failure in self.failures],
        }
