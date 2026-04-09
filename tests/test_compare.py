from __future__ import annotations

import pytest

from optkit.exceptions import InputValidationError
from optkit.io import load_json_file
from optkit.models import ComparisonReport, SolveResult, SolverFailure
from optkit.registry import build_problem
from optkit.runner import compare_solvers


def test_comparison_report_picks_best_result_for_minimize() -> None:
    report = ComparisonReport(
        problem_name="shift_scheduling",
        sense="minimize",
        results=[
            SolveResult(
                solver_name="greedy",
                problem_name="shift_scheduling",
                objective_value=150.0,
                feasible=True,
                runtime_seconds=0.01,
                solution={},
            ),
            SolveResult(
                solver_name="heuristic_b",
                problem_name="shift_scheduling",
                objective_value=120.0,
                feasible=True,
                runtime_seconds=0.02,
                solution={},
            ),
        ],
        failures=[
            SolverFailure(
                solver_name="bad_solver",
                problem_name="shift_scheduling",
                runtime_seconds=0.03,
                error_type="SolverExecutionError",
                error_message="boom",
            )
        ],
    )

    assert report.best_result() is not None
    assert report.best_result().solver_name == "heuristic_b"
    assert report.to_dict()["failure_count"] == 1


def test_compare_budget_problem_runs_multiple_solvers(example_paths) -> None:
    problem = build_problem("budget_allocation", load_json_file(example_paths["budget_allocation"]))
    report = compare_solvers(problem, ["greedy", "scipy"])

    assert len(report.results) == 2
    assert report.best_result() is not None
    assert report.best_result().feasible is True
    assert report.failures == []


def test_compare_shift_problem_records_unsupported_solver_failure(example_paths) -> None:
    problem = build_problem("shift_scheduling", load_json_file(example_paths["shift_scheduling"]))
    report = compare_solvers(problem, ["greedy", "scipy"])

    assert len(report.results) == 1
    assert len(report.failures) == 1
    assert report.failures[0].solver_name == "scipy"
    assert report.best_result() is not None


def test_compare_raises_for_unknown_solver_name(example_paths) -> None:
    problem = build_problem("budget_allocation", load_json_file(example_paths["budget_allocation"]))

    with pytest.raises(InputValidationError, match="Unknown solver"):
        compare_solvers(problem, ["greedy", "not_a_solver"])
