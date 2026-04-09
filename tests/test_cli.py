from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from optkit.cli import app

runner = CliRunner()
ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"


def test_list_problems_command() -> None:
    result = runner.invoke(app, ["list-problems"])
    assert result.exit_code == 0
    assert "budget_allocation" in result.stdout
    assert "shift_scheduling" in result.stdout


def test_list_solvers_command() -> None:
    result = runner.invoke(app, ["list-solvers"])
    assert result.exit_code == 0
    assert "greedy" in result.stdout
    assert "scipy" in result.stdout


def test_solve_command_json_output() -> None:
    result = runner.invoke(
        app,
        [
            "solve",
            "budget_allocation",
            "--input",
            str(EXAMPLES / "budget_allocation.json"),
            "--solver",
            "greedy",
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["problem_name"] == "budget_allocation"
    assert payload["solver_name"] == "greedy"


def test_compare_command_table_output() -> None:
    result = runner.invoke(
        app,
        [
            "compare",
            "budget_allocation",
            "--input",
            str(EXAMPLES / "budget_allocation.json"),
            "--solver",
            "greedy",
            "--solver",
            "scipy",
        ],
    )

    assert result.exit_code == 0
    assert "Best:" in result.stdout
    assert "Results:" in result.stdout
