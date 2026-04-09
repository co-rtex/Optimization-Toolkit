"""High-level orchestration for solving and comparing problems."""

from __future__ import annotations

from collections.abc import Iterable
from time import perf_counter

from optkit.exceptions import InputValidationError, UnsupportedSolverError
from optkit.models import ComparisonReport, SolveResult, SolverFailure
from optkit.problems import Problem
from optkit.registry import get_solver


def solve_problem(problem: Problem, solver_name: str, *, verbose: bool = False) -> SolveResult:
    """Solve a problem using a named solver."""

    solver = get_solver(solver_name)
    if not solver.supports(problem):
        raise UnsupportedSolverError(
            f"Solver '{solver_name}' does not support problem '{problem.name}'. "
            f"Supported solvers: {', '.join(problem.supported_solvers())}"
        )
    return solver.solve(problem, verbose=verbose)


def compare_solvers(
    problem: Problem,
    solver_names: Iterable[str],
    *,
    verbose: bool = False,
) -> ComparisonReport:
    """Run multiple solvers against the same problem and aggregate their results."""

    deduped_solver_names = list(dict.fromkeys(solver_names))
    for solver_name in deduped_solver_names:
        get_solver(solver_name)

    results: list[SolveResult] = []
    failures: list[SolverFailure] = []
    for solver_name in deduped_solver_names:
        start = perf_counter()
        try:
            results.append(solve_problem(problem, solver_name, verbose=verbose))
        except InputValidationError:
            raise
        except Exception as exc:  # pragma: no cover - higher-level tests cover this behavior
            failures.append(
                SolverFailure(
                    solver_name=solver_name,
                    problem_name=problem.name,
                    runtime_seconds=perf_counter() - start,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    metadata={"supported_solvers": list(problem.supported_solvers())},
                )
            )
    return ComparisonReport(
        problem_name=problem.name,
        sense=problem.sense,
        results=results,
        failures=failures,
    )
