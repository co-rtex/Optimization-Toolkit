"""Helpers for comparing solver results."""

from __future__ import annotations

from optkit.models import OptimizationSense, SolveResult


def rank_results(
    results: list[SolveResult], sense: OptimizationSense, *, feasible_only: bool = False
) -> list[SolveResult]:
    """Return results ordered by objective value."""

    pool = [result for result in results if result.feasible] if feasible_only else list(results)
    reverse = sense == "maximize"
    return sorted(pool, key=lambda item: item.objective_value, reverse=reverse)


def pick_best_result(results: list[SolveResult], sense: OptimizationSense) -> SolveResult | None:
    """Return the best feasible result for the given optimization sense."""

    ranked = rank_results(results, sense, feasible_only=True)
    return ranked[0] if ranked else None
