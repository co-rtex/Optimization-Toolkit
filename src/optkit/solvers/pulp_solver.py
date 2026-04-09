"""PuLP-backed exact solver for discrete shift scheduling."""

from __future__ import annotations

from typing import Any

import pulp

from optkit.exceptions import SolverExecutionError, UnsupportedSolverError
from optkit.metrics import measure_runtime
from optkit.models import SolveResult
from optkit.problems import Problem, ShiftSchedulingProblem
from optkit.solvers.base import Solver


class PuLPSolver(Solver):
    """Use PuLP and CBC to solve discrete scheduling exactly."""

    name = "pulp"

    def supports(self, problem: Problem) -> bool:
        return isinstance(problem, ShiftSchedulingProblem)

    def solve(self, problem: Problem, *, verbose: bool = False) -> SolveResult:
        if not isinstance(problem, ShiftSchedulingProblem):
            raise UnsupportedSolverError(
                f"Solver '{self.name}' only supports shift scheduling; received '{problem.name}'."
            )

        def run() -> tuple[dict[str, Any], str]:
            model = pulp.LpProblem("shift_scheduling", pulp.LpMinimize)
            assignment_vars: dict[tuple[str, str], pulp.LpVariable] = {}
            shortfall_vars: dict[str, pulp.LpVariable] = {}

            for worker in problem.workers:
                for shift in problem.shifts:
                    if shift.name not in worker.available:
                        continue
                    assignment_vars[(worker.name, shift.name)] = pulp.LpVariable(
                        f"assign_{worker.name}_{shift.name}",
                        lowBound=0,
                        upBound=1,
                        cat=pulp.LpBinary,
                    )

            for shift in problem.shifts:
                shortfall_vars[shift.name] = pulp.LpVariable(
                    f"shortfall_{shift.name}",
                    lowBound=0,
                    cat=pulp.LpInteger,
                )

            model += pulp.lpSum(
                worker.cost_per_shift * assignment_vars[(worker.name, shift.name)]
                for worker in problem.workers
                for shift in problem.shifts
                if (worker.name, shift.name) in assignment_vars
            ) + pulp.lpSum(
                problem.understaff_penalty * shortfall_vars[shift.name] for shift in problem.shifts
            )

            for shift in problem.shifts:
                model += (
                    pulp.lpSum(
                        assignment_vars[(worker.name, shift.name)]
                        for worker in problem.workers
                        if (worker.name, shift.name) in assignment_vars
                    )
                    + shortfall_vars[shift.name]
                    == shift.required_workers
                )

            for worker in problem.workers:
                model += (
                    pulp.lpSum(
                        assignment_vars[(worker.name, shift.name)]
                        for shift in problem.shifts
                        if (worker.name, shift.name) in assignment_vars
                    )
                    <= worker.max_shifts
                )

            solver = pulp.PULP_CBC_CMD(msg=verbose)
            status_code = model.solve(solver)
            status = pulp.LpStatus.get(status_code, "Unknown")
            if status not in {"Optimal", "Integer Feasible"}:
                raise SolverExecutionError(f"PuLP solver did not find a usable solution: {status}")

            assignments_by_shift: dict[str, list[str]] = {
                shift.name: [] for shift in problem.shifts
            }
            for (worker_name, shift_name), variable in assignment_vars.items():
                value = variable.value()
                if value is not None and value >= 0.5:
                    assignments_by_shift[shift_name].append(worker_name)

            return problem.build_solution(assignments_by_shift), status

        solution_and_status, runtime_seconds = measure_runtime(run)
        solution, status = solution_and_status
        objective_value = problem.evaluate_solution(solution)
        violations = problem.constraint_violations(solution)
        metadata = {
            "algorithm": "pulp_cbc",
            "status": status,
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
