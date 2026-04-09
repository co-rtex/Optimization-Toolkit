"""SciPy-backed solver for continuous optimization problems."""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy.optimize import minimize

from optkit.exceptions import SolverExecutionError, UnsupportedSolverError
from optkit.metrics import measure_runtime
from optkit.models import SolveResult
from optkit.problems import ContinuousProblem, Problem
from optkit.solvers.base import Solver


class SciPySolver(Solver):
    """Use SciPy's SLSQP optimizer for constrained continuous problems."""

    name = "scipy"

    def supports(self, problem: Problem) -> bool:
        return isinstance(problem, ContinuousProblem)

    def solve(self, problem: Problem, *, verbose: bool = False) -> SolveResult:
        if not isinstance(problem, ContinuousProblem):
            raise UnsupportedSolverError(
                f"Solver '{self.name}' only supports continuous problems; "
                f"received '{problem.name}'."
            )

        direction = -1.0 if problem.sense == "maximize" else 1.0

        def run() -> Any:
            return minimize(
                lambda x: direction * problem.objective_from_vector(np.asarray(x, dtype=float)),
                problem.initial_guess(),
                method="SLSQP",
                bounds=problem.bounds(),
                constraints=problem.scipy_constraints(),
                options={"maxiter": 500, "ftol": 1e-9, "disp": verbose},
            )

        try:
            result, runtime_seconds = measure_runtime(run)
        except (
            Exception
        ) as exc:  # pragma: no cover - defensive guard around third-party library behavior
            raise SolverExecutionError(f"SciPy solver execution failed: {exc}") from exc

        vector = np.asarray(result.x, dtype=float)
        solution = problem.vector_to_solution(vector)
        objective_value = problem.evaluate_solution(solution)
        violations = problem.constraint_violations(solution)
        metadata = {
            "algorithm": "scipy_slsqp",
            "success": bool(result.success),
            "status": int(result.status),
            "message": str(result.message),
            "iterations": int(getattr(result, "nit", 0)),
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
