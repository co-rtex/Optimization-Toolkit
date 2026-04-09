"""Public package surface for the optkit framework."""

from optkit.exceptions import InputValidationError, SolverExecutionError, UnsupportedSolverError
from optkit.models import ComparisonReport, SolveResult, SolverFailure
from optkit.problems import (
    BudgetAllocationProblem,
    PortfolioAllocationProblem,
    Problem,
    ShiftSchedulingProblem,
)
from optkit.registry import (
    PROBLEM_REGISTRY,
    SOLVER_REGISTRY,
    build_problem,
    get_problem_class,
    get_solver,
    list_problem_names,
    list_solver_names,
)
from optkit.solvers import GreedySolver, PuLPSolver, SciPySolver, Solver

__all__ = [
    "BudgetAllocationProblem",
    "ComparisonReport",
    "GreedySolver",
    "InputValidationError",
    "PortfolioAllocationProblem",
    "PROBLEM_REGISTRY",
    "Problem",
    "PuLPSolver",
    "SOLVER_REGISTRY",
    "SciPySolver",
    "ShiftSchedulingProblem",
    "SolveResult",
    "Solver",
    "SolverExecutionError",
    "SolverFailure",
    "UnsupportedSolverError",
    "build_problem",
    "get_problem_class",
    "get_solver",
    "list_problem_names",
    "list_solver_names",
]

__version__ = "0.1.0"
