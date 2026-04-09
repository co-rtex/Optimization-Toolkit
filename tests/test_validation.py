from __future__ import annotations

import json
from pathlib import Path

import pytest

from optkit.exceptions import InputValidationError
from optkit.io import load_json_file
from optkit.registry import build_problem

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


@pytest.mark.parametrize(
    ("problem_name", "filename"),
    [
        ("budget_allocation", "budget_allocation.json"),
        ("portfolio_allocation", "portfolio_allocation.json"),
        ("shift_scheduling", "shift_scheduling.json"),
    ],
)
def test_example_inputs_parse_into_problem_instances(problem_name: str, filename: str) -> None:
    payload = load_json_file(EXAMPLES / filename)
    problem = build_problem(problem_name, payload)
    assert problem.name == problem_name


def test_load_json_file_rejects_invalid_top_level(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps([1, 2, 3]))

    with pytest.raises(InputValidationError):
        load_json_file(path)


def test_budget_problem_requires_budget_key() -> None:
    with pytest.raises(InputValidationError, match="budget"):
        build_problem("budget_allocation", {"options": []})
