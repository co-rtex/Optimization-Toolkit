"""High-level orchestration for solving and comparing problems."""

from __future__ import annotations

from collections.abc import Iterable

from optkit.exceptions import UnsupportedSolverError
from optkit.models import ComparisonReport, SolveResult
from optkit.registry import get_solver
from optkit.problems import Problem


def solve_problem(problem: Problem, solver_name: str, *, verbose: bool = False) -> SolveResult:
    """Solve a problem using a named solver."""

    solver = get_solver(solver_name)
    if not solver.supports(problem):
        raise UnsupportedSolverError(
            f"Solver '{solver_name}' does not support problem '{problem.name}'. "
            f"Supported solvers: {', '.join(problem.supported_solvers())}"
        )
    return solver.solve(problem, verbose=verbose)


def compare_solvers(problem: Problem, solver_names: Iterable[str], *, verbose: bool = False) -> ComparisonReport:
    """Run multiple solvers against the same problem and aggregate their results."""

    results: list[SolveResult] = []
    for solver_name in solver_names:
        results.append(solve_problem(problem, solver_name, verbose=verbose))
    return ComparisonReport(problem_name=problem.name, sense=problem.sense, results=results)
