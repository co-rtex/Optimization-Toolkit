from __future__ import annotations

from optkit.problems import ShiftSchedulingProblem


def test_shift_problem_objective_and_constraints() -> None:
    problem = ShiftSchedulingProblem.from_dict(
        {
            "understaff_penalty": 200,
            "shifts": [
                {"name": "morning", "required_workers": 1},
                {"name": "evening", "required_workers": 1},
            ],
            "workers": [
                {
                    "name": "alice",
                    "cost_per_shift": 100,
                    "max_shifts": 2,
                    "available": ["morning", "evening"],
                },
                {"name": "bob", "cost_per_shift": 80, "max_shifts": 1, "available": ["morning"]},
            ],
        }
    )

    valid_solution = {
        "assignments": [
            {"shift": "morning", "workers": ["bob"]},
            {"shift": "evening", "workers": ["alice"]},
        ]
    }

    assert problem.evaluate_solution(valid_solution) == 180.0
    assert problem.is_feasible(valid_solution) is True


def test_shift_problem_flags_understaffing() -> None:
    problem = ShiftSchedulingProblem.from_dict(
        {
            "understaff_penalty": 200,
            "shifts": [
                {"name": "morning", "required_workers": 1},
                {"name": "evening", "required_workers": 1},
            ],
            "workers": [
                {"name": "alice", "cost_per_shift": 100, "max_shifts": 1, "available": ["morning"]},
            ],
        }
    )

    invalid_solution = {
        "assignments": [
            {"shift": "morning", "workers": ["alice"]},
            {"shift": "evening", "workers": []},
        ]
    }

    assert problem.evaluate_solution(invalid_solution) == 300.0
    assert problem.is_feasible(invalid_solution) is False
