from __future__ import annotations

from optkit.problems import BudgetAllocationProblem


def test_budget_objective_and_feasibility() -> None:
    problem = BudgetAllocationProblem.from_dict(
        {
            "budget": 100,
            "options": [
                {
                    "name": "alpha",
                    "expected_return": 2.0,
                    "min_allocation": 0,
                    "max_allocation": 70,
                },
                {
                    "name": "beta",
                    "expected_return": 1.0,
                    "min_allocation": 10,
                    "max_allocation": 100,
                },
            ],
        }
    )

    solution = {
        "allocations": {
            "alpha": 70,
            "beta": 30,
        }
    }

    assert problem.evaluate_solution(solution) == 170.0
    assert problem.is_feasible(solution) is True


def test_budget_feasibility_catches_total_budget_mismatch() -> None:
    problem = BudgetAllocationProblem.from_dict(
        {
            "budget": 50,
            "options": [
                {
                    "name": "alpha",
                    "expected_return": 1.2,
                    "min_allocation": 0,
                    "max_allocation": 50,
                },
                {"name": "beta", "expected_return": 0.9, "min_allocation": 0, "max_allocation": 50},
            ],
        }
    )

    violations = problem.constraint_violations({"allocations": {"alpha": 20, "beta": 20}})
    assert "Total allocation must equal the available budget." in violations
