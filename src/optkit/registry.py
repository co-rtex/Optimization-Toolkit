"""Registries for problems and solvers."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from optkit.exceptions import InputValidationError
from optkit.problems import (
    BudgetAllocationProblem,
    PortfolioAllocationProblem,
    Problem,
    ShiftSchedulingProblem,
)
from optkit.solvers import GreedySolver, PuLPSolver, SciPySolver, Solver

PROBLEM_REGISTRY: dict[str, type[Problem]] = {
    "budget_allocation": BudgetAllocationProblem,
    "portfolio_allocation": PortfolioAllocationProblem,
    "shift_scheduling": ShiftSchedulingProblem,
}

SOLVER_REGISTRY: dict[str, type[Solver]] = {
    "greedy": GreedySolver,
    "pulp": PuLPSolver,
    "scipy": SciPySolver,
}


def list_problem_names() -> list[str]:
    """Return the registered problem names."""

    return sorted(PROBLEM_REGISTRY)


def list_solver_names() -> list[str]:
    """Return the registered solver names."""

    return sorted(SOLVER_REGISTRY)


def get_problem_class(name: str) -> type[Problem]:
    """Return the problem class registered under a name."""

    try:
        return PROBLEM_REGISTRY[name]
    except KeyError as exc:
        available = ", ".join(list_problem_names())
        raise InputValidationError(
            f"Unknown problem '{name}'. Available problems: {available}"
        ) from exc


def build_problem(name: str, payload: Mapping[str, Any]) -> Problem:
    """Instantiate a problem from a registry name and JSON-like payload."""

    problem_class = get_problem_class(name)
    return problem_class.from_dict(payload)


def get_solver(name: str) -> Solver:
    """Instantiate a solver registered under a name."""

    try:
        solver_class = SOLVER_REGISTRY[name]
    except KeyError as exc:
        available = ", ".join(list_solver_names())
        raise InputValidationError(
            f"Unknown solver '{name}'. Available solvers: {available}"
        ) from exc
    return solver_class()
