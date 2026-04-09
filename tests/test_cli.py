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
    assert "pulp" in result.stdout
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


def test_validate_command_json_output() -> None:
    result = runner.invoke(
        app,
        [
            "validate",
            "portfolio_allocation",
            "--input",
            str(EXAMPLES / "portfolio_allocation.json"),
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["valid"] is True
    assert payload["problem_name"] == "portfolio_allocation"


def test_validate_command_invalid_input_exits_nonzero() -> None:
    result = runner.invoke(
        app,
        [
            "validate",
            "budget_allocation",
            "--input",
            str(EXAMPLES / "does_not_exist.json"),
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["valid"] is False


def test_compare_command_records_partial_failures_without_failing_process() -> None:
    result = runner.invoke(
        app,
        [
            "compare",
            "shift_scheduling",
            "--input",
            str(EXAMPLES / "shift_scheduling.json"),
            "--solver",
            "greedy",
            "--solver",
            "scipy",
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["successful_solver_count"] == 1
    assert payload["failure_count"] == 1


def test_compare_command_exits_nonzero_when_all_solvers_fail() -> None:
    result = runner.invoke(
        app,
        [
            "compare",
            "shift_scheduling",
            "--input",
            str(EXAMPLES / "shift_scheduling.json"),
            "--solver",
            "scipy",
            "--output",
            "json",
        ],
    )

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["all_solvers_failed"] is True
    assert payload["failure_count"] == 1


def test_solve_command_output_file_writes_json_payload(tmp_path: Path) -> None:
    output_path = tmp_path / "solve-report.json"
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
            "--output-file",
            str(output_path),
        ],
    )

    assert result.exit_code == 0
    stdout_payload = json.loads(result.stdout)
    file_payload = json.loads(output_path.read_text())
    assert stdout_payload == file_payload


def test_output_file_requires_json_output() -> None:
    result = runner.invoke(
        app,
        [
            "solve",
            "budget_allocation",
            "--input",
            str(EXAMPLES / "budget_allocation.json"),
            "--solver",
            "greedy",
            "--output-file",
            str(EXAMPLES / "report.json"),
        ],
    )

    assert result.exit_code == 1
    assert "--output-file is only supported when --output json is used." in result.stderr
