"""Typer-powered command line interface for the toolkit."""

from __future__ import annotations

import json
from enum import Enum
from inspect import getdoc
from pathlib import Path
from typing import Annotated, Any

import typer

from optkit.exceptions import InputValidationError, OptkitError
from optkit.io import load_json_file
from optkit.models import ComparisonReport, SolveResult
from optkit.problems import (
    BudgetAllocationProblem,
    PortfolioAllocationProblem,
    Problem,
    ShiftSchedulingProblem,
)
from optkit.registry import PROBLEM_REGISTRY, SOLVER_REGISTRY, build_problem
from optkit.runner import compare_solvers, solve_problem


class OutputFormat(str, Enum):
    """Supported CLI output formats."""

    table = "table"
    json = "json"


app = typer.Typer(
    no_args_is_help=True, help="Solve reusable optimization problems from the command line."
)


def _doc_summary(obj: Any) -> str:
    doc = getdoc(obj) or ""
    return doc.splitlines()[0] if doc else "No description available."


def _format_float(value: float) -> str:
    return f"{value:,.6f}"


def _handle_error(exc: Exception) -> None:
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code=1) from exc


def _ensure_output_contract(output_format: OutputFormat, output_file: Path | None) -> None:
    if output_file is not None and output_format is not OutputFormat.json:
        raise InputValidationError("--output-file is only supported when --output json is used.")


def _emit_json_payload(payload: dict[str, Any], output_file: Path | None) -> None:
    text = json.dumps(payload, indent=2)
    if output_file is not None:
        if not output_file.parent.exists():
            raise InputValidationError(f"Output directory does not exist: {output_file.parent}")
        output_file.write_text(f"{text}\n")
    typer.echo(text)


def _problem_highlights(problem: Problem) -> dict[str, Any]:
    if isinstance(problem, BudgetAllocationProblem):
        return {
            "budget": problem.budget,
            "option_count": len(problem.options),
            "options": [option.name for option in problem.options],
        }
    if isinstance(problem, PortfolioAllocationProblem):
        return {
            "risk_aversion": problem.risk_aversion,
            "asset_count": len(problem.assets),
            "assets": [asset.name for asset in problem.assets],
        }
    if isinstance(problem, ShiftSchedulingProblem):
        return {
            "shift_count": len(problem.shifts),
            "worker_count": len(problem.workers),
            "understaff_penalty": problem.understaff_penalty,
        }
    return {}


def _build_validation_payload(problem: Problem) -> dict[str, Any]:
    return {
        "valid": True,
        "problem_name": problem.name,
        "sense": problem.sense,
        "supported_solvers": list(problem.supported_solvers()),
        "highlights": _problem_highlights(problem),
    }


def _build_invalid_validation_payload(problem_name: str, exc: Exception) -> dict[str, Any]:
    return {
        "valid": False,
        "problem_name": problem_name,
        "error": {
            "type": type(exc).__name__,
            "message": str(exc),
        },
    }


def _emit_result(
    result: SolveResult, *, output_format: OutputFormat, output_file: Path | None
) -> None:
    _ensure_output_contract(output_format, output_file)
    if output_format is OutputFormat.json:
        _emit_json_payload(result.to_dict(), output_file)
        return

    typer.echo(f"Problem:    {result.problem_name}")
    typer.echo(f"Solver:     {result.solver_name}")
    typer.echo(f"Objective:  {_format_float(result.objective_value)}")
    typer.echo(f"Feasible:   {'yes' if result.feasible else 'no'}")
    typer.echo(f"Runtime:    {result.runtime_seconds:.6f}s")
    summary = result.metadata.get("solution_summary", "See JSON output for full details.")
    typer.echo(f"Summary:    {summary}")
    if result.violations:
        typer.echo("Violations:")
        for violation in result.violations:
            typer.echo(f"  - {violation}")


def _emit_comparison(
    report: ComparisonReport,
    *,
    output_format: OutputFormat,
    output_file: Path | None,
) -> None:
    _ensure_output_contract(output_format, output_file)
    if output_format is OutputFormat.json:
        _emit_json_payload(report.to_dict(), output_file)
        return

    typer.echo(f"Problem: {report.problem_name}")
    typer.echo(f"Sense:   {report.sense}")
    best = report.best_result()
    if best is not None:
        best_summary = (
            f"{best.solver_name} "
            f"({_format_float(best.objective_value)}, {best.runtime_seconds:.6f}s, feasible)"
        )
        typer.echo(
            "Best:    "
            f"{best_summary}"
        )
    else:
        typer.echo("Best:    No successful solver run.")
    typer.echo("")

    if report.results:
        typer.echo("Results:")
        for result in report.results:
            feasible_flag = "yes" if result.feasible else "no "
            typer.echo(
                f"- {result.solver_name:<8} objective={_format_float(result.objective_value):>12} "
                f"feasible={feasible_flag:>3} runtime={result.runtime_seconds:.6f}s"
            )
            if result.violations:
                typer.echo(f"  violations: {', '.join(result.violations)}")

    if report.failures:
        if report.results:
            typer.echo("")
        typer.echo("Failures:")
        for failure in report.failures:
            typer.echo(
                f"- {failure.solver_name:<8} {failure.error_type}: {failure.error_message} "
                f"(runtime={failure.runtime_seconds:.6f}s)"
            )


def _emit_validation(
    payload: dict[str, Any],
    *,
    output_format: OutputFormat,
    output_file: Path | None,
) -> None:
    _ensure_output_contract(output_format, output_file)
    if output_format is OutputFormat.json:
        _emit_json_payload(payload, output_file)
        return

    typer.echo(f"Problem:            {payload['problem_name']}")
    typer.echo(f"Valid:              {'yes' if payload['valid'] else 'no'}")
    if payload["valid"]:
        typer.echo(f"Sense:              {payload['sense']}")
        typer.echo(f"Supported solvers:  {', '.join(payload['supported_solvers'])}")
        highlights = payload["highlights"]
        for key, value in highlights.items():
            typer.echo(f"{key.replace('_', ' ').title():<19} {value}")
    else:
        error = payload["error"]
        typer.echo(f"Error type:         {error['type']}")
        typer.echo(f"Error:              {error['message']}")


def _load_problem(problem_name: str, input_path: Path) -> Problem:
    payload = load_json_file(input_path)
    return build_problem(problem_name, payload)


@app.command("list-problems")
def list_problems() -> None:
    """List all registered problem types."""

    for name, problem_class in sorted(PROBLEM_REGISTRY.items()):
        typer.echo(f"{name}: {_doc_summary(problem_class)}")
        typer.echo(f"  supported solvers: {', '.join(problem_class.supported_solvers())}")


@app.command("list-solvers")
def list_solvers() -> None:
    """List all registered solver backends."""

    for name, solver_class in sorted(SOLVER_REGISTRY.items()):
        typer.echo(f"{name}: {_doc_summary(solver_class)}")


@app.command()
def validate(
    problem_name: Annotated[str, typer.Argument(help="Problem type to validate.")],
    input_path: Annotated[Path, typer.Option("--input", "-i", help="Path to a JSON input file.")],
    output_format: Annotated[
        OutputFormat,
        typer.Option("--output", help="Output format."),
    ] = OutputFormat.table,
    output_file: Annotated[
        Path | None,
        typer.Option("--output-file", help="Write the JSON payload to a file."),
    ] = None,
) -> None:
    """Validate and summarize a problem input file."""

    _ensure_output_contract(output_format, output_file)
    try:
        problem = _load_problem(problem_name, input_path)
        payload = _build_validation_payload(problem)
        exit_code = 0
    except (OptkitError, FileNotFoundError, OSError) as exc:
        payload = _build_invalid_validation_payload(problem_name, exc)
        exit_code = 1

    _emit_validation(payload, output_format=output_format, output_file=output_file)
    if exit_code != 0:
        raise typer.Exit(code=exit_code)


@app.command()
def solve(
    problem_name: Annotated[str, typer.Argument(help="Problem type to solve.")],
    input_path: Annotated[Path, typer.Option("--input", "-i", help="Path to a JSON input file.")],
    solver_name: Annotated[str, typer.Option("--solver", "-s", help="Solver backend to use.")],
    output_format: Annotated[
        OutputFormat,
        typer.Option("--output", help="Output format."),
    ] = OutputFormat.table,
    output_file: Annotated[
        Path | None,
        typer.Option("--output-file", help="Write the JSON payload to a file."),
    ] = None,
    verbose: Annotated[
        bool, typer.Option("--verbose", help="Include extra diagnostic details.")
    ] = False,
) -> None:
    """Solve a problem with a single solver."""

    try:
        problem = _load_problem(problem_name, input_path)
        result = solve_problem(problem, solver_name, verbose=verbose)
        if verbose and "solution_summary" not in result.metadata:
            result.metadata["solution_summary"] = problem.describe_solution(result.solution)
        _emit_result(result, output_format=output_format, output_file=output_file)
    except (OptkitError, FileNotFoundError, OSError) as exc:
        _handle_error(exc)


@app.command()
def compare(
    problem_name: Annotated[str, typer.Argument(help="Problem type to solve.")],
    input_path: Annotated[Path, typer.Option("--input", "-i", help="Path to a JSON input file.")],
    solver_names: Annotated[
        list[str] | None,
        typer.Option("--solver", "-s", help="Solver(s) to compare."),
    ] = None,
    output_format: Annotated[
        OutputFormat,
        typer.Option("--output", help="Output format."),
    ] = OutputFormat.table,
    output_file: Annotated[
        Path | None,
        typer.Option("--output-file", help="Write the JSON payload to a file."),
    ] = None,
    verbose: Annotated[
        bool, typer.Option("--verbose", help="Include extra diagnostic details.")
    ] = False,
) -> None:
    """Compare multiple solvers on the same problem instance."""

    try:
        problem = _load_problem(problem_name, input_path)
        requested_solvers = solver_names or list(problem.supported_solvers())
        report = compare_solvers(problem, requested_solvers, verbose=verbose)
        if verbose:
            for result in report.results:
                result.metadata.setdefault(
                    "solution_summary", problem.describe_solution(result.solution)
                )
        _emit_comparison(report, output_format=output_format, output_file=output_file)
        if not report.has_successes():
            raise typer.Exit(code=1)
    except typer.Exit:
        raise
    except (OptkitError, FileNotFoundError, OSError) as exc:
        _handle_error(exc)


def main() -> None:
    """Run the CLI application."""

    app()
