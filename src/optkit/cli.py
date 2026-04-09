"""Typer-powered command line interface for the toolkit."""

from __future__ import annotations

import json
from inspect import getdoc
from pathlib import Path
from typing import Any

import typer

from optkit.exceptions import InputValidationError, OptkitError, UnsupportedSolverError
from optkit.io import load_json_file
from optkit.models import ComparisonReport, SolveResult
from optkit.registry import PROBLEM_REGISTRY, SOLVER_REGISTRY, build_problem, get_solver
from optkit.runner import compare_solvers, solve_problem

app = typer.Typer(no_args_is_help=True, help="Solve reusable optimization problems from the command line.")


def _doc_summary(obj: Any) -> str:
    doc = getdoc(obj) or ""
    return doc.splitlines()[0] if doc else "No description available."


def _format_float(value: float) -> str:
    return f"{value:,.6f}"


def _emit_result(result: SolveResult, *, output_format: str) -> None:
    if output_format == "json":
        typer.echo(json.dumps(result.to_dict(), indent=2))
        return

    typer.echo(f"Problem:    {result.problem_name}")
    typer.echo(f"Solver:     {result.solver_name}")
    typer.echo(f"Objective:  {_format_float(result.objective_value)}")
    typer.echo(f"Feasible:   {'yes' if result.feasible else 'no'}")
    typer.echo(f"Runtime:    {result.runtime_seconds:.6f}s")
    summary = result.metadata.get("solution_summary")
    if summary is None:
        summary = "See JSON output for full details."
    typer.echo(f"Summary:    {summary}")
    if result.violations:
        typer.echo("Violations:")
        for violation in result.violations:
            typer.echo(f"  - {violation}")


def _emit_comparison(report: ComparisonReport, *, output_format: str) -> None:
    if output_format == "json":
        typer.echo(json.dumps(report.to_dict(), indent=2))
        return

    typer.echo(f"Problem: {report.problem_name}")
    typer.echo(f"Sense:   {report.sense}")
    best = report.best_result()
    if best is not None:
        typer.echo(
            "Best:    "
            f"{best.solver_name} ({_format_float(best.objective_value)}, {best.runtime_seconds:.6f}s, feasible)"
        )
    else:
        typer.echo("Best:    No feasible solution found.")
        best_attempt = report.best_attempt()
        if best_attempt is not None:
            typer.echo(
                "Attempt: "
                f"{best_attempt.solver_name} ({_format_float(best_attempt.objective_value)}, {best_attempt.runtime_seconds:.6f}s)"
            )
    typer.echo("")
    typer.echo("Results:")
    for result in report.results:
        typer.echo(
            f"- {result.solver_name:<8} objective={_format_float(result.objective_value):>12} "
            f"feasible={'yes' if result.feasible else 'no ':>3} runtime={result.runtime_seconds:.6f}s"
        )
        if result.violations:
            typer.echo(f"  violations: {', '.join(result.violations)}")


def _load_problem(problem_name: str, input_path: Path):
    payload = load_json_file(input_path)
    return build_problem(problem_name, payload)


def _handle_error(exc: Exception) -> None:
    typer.echo(f"Error: {exc}", err=True)
    raise typer.Exit(code=1) from exc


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
def solve(
    problem_name: str = typer.Argument(..., help="Problem type to solve."),
    input_path: Path = typer.Option(..., "--input", "-i", help="Path to a JSON input file."),
    solver_name: str = typer.Option(..., "--solver", "-s", help="Solver backend to use."),
    output_format: str = typer.Option("table", "--output", help="Output format: table or json."),
    verbose: bool = typer.Option(False, "--verbose", help="Include extra diagnostic details."),
) -> None:
    """Solve a problem with a single solver."""

    try:
        problem = _load_problem(problem_name, input_path)
        result = solve_problem(problem, solver_name, verbose=verbose)
        if verbose and "solution_summary" not in result.metadata:
            result.metadata["solution_summary"] = problem.describe_solution(result.solution)
        _emit_result(result, output_format=output_format)
    except (OptkitError, FileNotFoundError, UnsupportedSolverError) as exc:
        _handle_error(exc)


@app.command()
def compare(
    problem_name: str = typer.Argument(..., help="Problem type to solve."),
    input_path: Path = typer.Option(..., "--input", "-i", help="Path to a JSON input file."),
    solver_names: list[str] = typer.Option(None, "--solver", "-s", help="Solver(s) to compare."),
    output_format: str = typer.Option("table", "--output", help="Output format: table or json."),
    verbose: bool = typer.Option(False, "--verbose", help="Include extra diagnostic details."),
) -> None:
    """Compare multiple solvers on the same problem instance."""

    try:
        problem = _load_problem(problem_name, input_path)
        requested_solvers = solver_names or list(problem.supported_solvers())
        deduped_solver_names = list(dict.fromkeys(requested_solvers))
        unsupported = [name for name in deduped_solver_names if name not in problem.supported_solvers()]
        if unsupported:
            raise UnsupportedSolverError(
                f"Problem '{problem.name}' does not support solver(s): {', '.join(unsupported)}. "
                f"Supported solvers: {', '.join(problem.supported_solvers())}"
            )
        report = compare_solvers(problem, deduped_solver_names, verbose=verbose)
        if verbose:
            for result in report.results:
                result.metadata.setdefault("solution_summary", problem.describe_solution(result.solution))
        _emit_comparison(report, output_format=output_format)
    except (OptkitError, FileNotFoundError) as exc:
        _handle_error(exc)


def main() -> None:
    """Run the CLI application."""

    app()
