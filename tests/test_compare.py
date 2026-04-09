from __future__ import annotations

from optkit.models import ComparisonReport, SolveResult
from optkit.registry import build_problem
from optkit.io import load_json_file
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
    )

    assert report.best_result() is not None
    assert report.best_result().solver_name == "heuristic_b"


def test_compare_budget_problem_runs_multiple_solvers(example_paths) -> None:
    problem = build_problem("budget_allocation", load_json_file(example_paths["budget_allocation"]))
    report = compare_solvers(problem, ["greedy", "scipy"])

    assert len(report.results) == 2
    assert report.best_result() is not None
    assert report.best_result().feasible is True
