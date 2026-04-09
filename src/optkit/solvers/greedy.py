"""Greedy and heuristic solver implementation."""

from __future__ import annotations

from collections import Counter
from typing import Any

import numpy as np

from optkit.exceptions import SolverExecutionError, UnsupportedSolverError
from optkit.metrics import measure_runtime
from optkit.models import SolveResult
from optkit.problems import (
    BudgetAllocationProblem,
    PortfolioAllocationProblem,
    Problem,
    ShiftSchedulingProblem,
)
from optkit.solvers.base import Solver


class GreedySolver(Solver):
    """Lightweight heuristic solver for continuous and discrete examples."""

    name = "greedy"

    def supports(self, problem: Problem) -> bool:
        return isinstance(
            problem, (BudgetAllocationProblem, PortfolioAllocationProblem, ShiftSchedulingProblem)
        )

    def solve(self, problem: Problem, *, verbose: bool = False) -> SolveResult:
        if not self.supports(problem):
            raise UnsupportedSolverError(
                f"Solver '{self.name}' does not support problem '{problem.name}'."
            )

        def run() -> dict[str, Any]:
            if isinstance(problem, BudgetAllocationProblem):
                return self._solve_budget(problem)
            if isinstance(problem, PortfolioAllocationProblem):
                return self._solve_portfolio(problem)
            if isinstance(problem, ShiftSchedulingProblem):
                return self._solve_shift_scheduling(problem)
            raise SolverExecutionError(f"Unhandled problem type: {type(problem).__name__}")

        solution, runtime_seconds = measure_runtime(run)
        objective_value = problem.evaluate_solution(solution)
        violations = problem.constraint_violations(solution)
        metadata = {
            "algorithm": "greedy_heuristic",
            "supported": True,
            "solution_summary": problem.describe_solution(solution),
        }
        return SolveResult(
            solver_name=self.name,
            problem_name=problem.name,
            objective_value=objective_value,
            feasible=not violations,
            runtime_seconds=runtime_seconds,
            solution=solution,
            metadata=metadata,
            violations=violations,
        )

    def _solve_budget(self, problem: BudgetAllocationProblem) -> dict[str, Any]:
        vector = np.array([option.min_allocation for option in problem.options], dtype=float)
        remaining = problem.budget - float(np.sum(vector))
        ranked_indices = sorted(
            range(len(problem.options)),
            key=lambda index: problem.options[index].expected_return,
            reverse=True,
        )
        for index in ranked_indices:
            if remaining <= 1e-9:
                break
            option = problem.options[index]
            spare_capacity = option.max_allocation - vector[index]
            if spare_capacity <= 1e-9:
                continue
            allocation = min(spare_capacity, remaining)
            vector[index] += allocation
            remaining -= allocation
        return problem.vector_to_solution(vector)

    def _solve_portfolio(self, problem: PortfolioAllocationProblem) -> dict[str, Any]:
        vector = np.array([asset.min_weight for asset in problem.assets], dtype=float)
        remaining = 1.0 - float(np.sum(vector))
        ranked_indices = sorted(
            range(len(problem.assets)),
            key=lambda index: (
                problem.assets[index].expected_return
                - problem.risk_aversion * problem.assets[index].risk
            ),
            reverse=True,
        )
        for index in ranked_indices:
            if remaining <= 1e-9:
                break
            asset = problem.assets[index]
            spare_capacity = asset.max_weight - vector[index]
            if spare_capacity <= 1e-9:
                continue
            weight = min(spare_capacity, remaining)
            vector[index] += weight
            remaining -= weight
        return problem.vector_to_solution(vector)

    def _solve_shift_scheduling(self, problem: ShiftSchedulingProblem) -> dict[str, Any]:
        assignments: dict[str, list[str]] = {shift.name: [] for shift in problem.shifts}
        worker_loads: Counter[str] = Counter()
        workers_by_name = {worker.name: worker for worker in problem.workers}

        for shift in problem.shifts:
            candidates = sorted(
                (
                    worker
                    for worker in problem.workers
                    if shift.name in worker.available
                    and worker_loads[worker.name] < worker.max_shifts
                ),
                key=lambda worker: (
                    worker.cost_per_shift,
                    worker.max_shifts - worker_loads[worker.name],
                    worker.name,
                ),
            )
            for worker in candidates:
                if len(assignments[shift.name]) >= shift.required_workers:
                    break
                if worker.name in assignments[shift.name]:
                    continue
                assignments[shift.name].append(worker.name)
                worker_loads[worker.name] += 1

        solution = problem.build_solution(assignments)
        solution["worker_loads"] = {name: worker_loads.get(name, 0) for name in workers_by_name}
        return solution
