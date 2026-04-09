from __future__ import annotations

from pathlib import Path

import pytest

from optkit.exceptions import UnsupportedSolverError
from optkit.io import load_json_file
from optkit.registry import build_problem
from optkit.runner import solve_problem
from optkit.solvers import PuLPSolver, SciPySolver

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def test_greedy_budget_solver_returns_feasible_solution() -> None:
    problem = build_problem(
        "budget_allocation", load_json_file(EXAMPLES / "budget_allocation.json")
    )
    result = solve_problem(problem, "greedy")
    assert result.feasible is True
    assert result.objective_value > 0


def test_scipy_budget_solver_returns_feasible_solution() -> None:
    problem = build_problem(
        "budget_allocation", load_json_file(EXAMPLES / "budget_allocation.json")
    )
    result = solve_problem(problem, "scipy")
    assert result.feasible is True
    assert result.metadata["success"] is True


def test_scipy_portfolio_solver_returns_feasible_solution() -> None:
    problem = build_problem(
        "portfolio_allocation", load_json_file(EXAMPLES / "portfolio_allocation.json")
    )
    result = solve_problem(problem, "scipy")
    assert result.feasible is True
    assert result.objective_value > 0


def test_scipy_solver_rejects_shift_scheduling() -> None:
    problem = build_problem("shift_scheduling", load_json_file(EXAMPLES / "shift_scheduling.json"))
    solver = SciPySolver()
    with pytest.raises(UnsupportedSolverError):
        solver.solve(problem)


def test_pulp_shift_solver_returns_feasible_solution() -> None:
    problem = build_problem("shift_scheduling", load_json_file(EXAMPLES / "shift_scheduling.json"))
    result = solve_problem(problem, "pulp")

    assert result.feasible is True
    assert result.metadata["status"] == "Optimal"


def test_pulp_shift_solver_matches_or_beats_greedy() -> None:
    problem = build_problem("shift_scheduling", load_json_file(EXAMPLES / "shift_scheduling.json"))
    greedy_result = solve_problem(problem, "greedy")
    pulp_result = solve_problem(problem, "pulp")

    assert pulp_result.objective_value <= greedy_result.objective_value


def test_pulp_solver_rejects_continuous_problem() -> None:
    problem = build_problem(
        "budget_allocation", load_json_file(EXAMPLES / "budget_allocation.json")
    )
    solver = PuLPSolver()

    with pytest.raises(UnsupportedSolverError):
        solver.solve(problem)
