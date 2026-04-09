"""Continuous budget allocation optimization problem."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

import numpy as np
from numpy.typing import NDArray

from optkit.constraints import (
    ensure_list,
    ensure_mapping,
    ensure_non_negative_number,
    ensure_number,
    ensure_string,
    require_keys,
    validate_bounds,
)
from optkit.exceptions import InputValidationError
from optkit.models import OptimizationSense
from optkit.problems.base import ContinuousProblem
from optkit.problems.utils import fill_to_total


@dataclass(slots=True)
class BudgetOption:
    """A single channel or category within a budget allocation problem."""

    name: str
    expected_return: float
    min_allocation: float
    max_allocation: float


@dataclass(slots=True)
class BudgetAllocationProblem(ContinuousProblem):
    """Allocate a fixed budget across options to maximize expected return."""

    options: list[BudgetOption]
    budget: float

    name: ClassVar[str] = "budget_allocation"
    sense: ClassVar[OptimizationSense] = "maximize"

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "BudgetAllocationProblem":
        payload = ensure_mapping(payload, "budget_allocation")
        require_keys(payload, ["budget", "options"], "budget_allocation")

        budget = ensure_number(payload["budget"], "budget_allocation.budget", minimum=0.0)
        option_payloads = ensure_list(payload["options"], "budget_allocation.options")
        if not option_payloads:
            raise InputValidationError(
                "budget_allocation.options must contain at least one option."
            )

        options: list[BudgetOption] = []
        for index, raw_option in enumerate(option_payloads):
            context = f"budget_allocation.options[{index}]"
            option = ensure_mapping(raw_option, context)
            require_keys(option, ["name", "expected_return"], context)
            name = ensure_string(option["name"], f"{context}.name")
            expected_return = ensure_number(option["expected_return"], f"{context}.expected_return")
            min_allocation = ensure_non_negative_number(
                option.get("min_allocation", 0.0), f"{context}.min_allocation"
            )
            max_allocation = ensure_number(
                option.get("max_allocation", budget), f"{context}.max_allocation", minimum=0.0
            )
            validate_bounds(min_allocation, max_allocation, context)
            options.append(
                BudgetOption(
                    name=name,
                    expected_return=expected_return,
                    min_allocation=min_allocation,
                    max_allocation=max_allocation,
                )
            )

        problem = cls(options=options, budget=budget)
        lower_bounds = np.array([option.min_allocation for option in options], dtype=float)
        upper_bounds = np.array([option.max_allocation for option in options], dtype=float)
        fill_to_total(problem.budget, lower_bounds, upper_bounds)
        return problem

    @classmethod
    def supported_solvers(cls) -> tuple[str, ...]:
        return ("greedy", "scipy")

    def bounds(self) -> list[tuple[float, float]]:
        return [(option.min_allocation, option.max_allocation) for option in self.options]

    def initial_guess(self) -> NDArray[np.float64]:
        lowers = np.array([option.min_allocation for option in self.options], dtype=float)
        uppers = np.array([option.max_allocation for option in self.options], dtype=float)
        return fill_to_total(self.budget, lowers, uppers)

    def objective_from_vector(self, vector: NDArray[np.float64]) -> float:
        returns = np.array([option.expected_return for option in self.options], dtype=float)
        return float(np.dot(vector, returns))

    def vector_to_solution(self, vector: NDArray[np.float64]) -> dict[str, Any]:
        allocations = {
            option.name: round(float(value), 6)
            for option, value in zip(self.options, vector, strict=True)
        }
        total_allocated = float(np.sum(vector))
        return {
            "allocations": allocations,
            "total_allocated": round(total_allocated, 6),
            "remaining_budget": round(self.budget - total_allocated, 6),
        }

    def solution_to_vector(self, solution: Mapping[str, Any]) -> NDArray[np.float64]:
        allocations = solution.get("allocations")
        if not isinstance(allocations, Mapping):
            raise InputValidationError("Budget solutions must include an 'allocations' object.")
        return np.array([float(allocations[option.name]) for option in self.options], dtype=float)

    def scipy_constraints(self) -> list[dict[str, Any]]:
        return [{"type": "eq", "fun": lambda x: float(np.sum(x)) - self.budget}]

    def evaluate_solution(self, solution: Mapping[str, Any]) -> float:
        vector = self.solution_to_vector(solution)
        return self.objective_from_vector(vector)

    def constraint_violations(self, solution: Mapping[str, Any]) -> list[str]:
        allocations = solution.get("allocations")
        if not isinstance(allocations, Mapping):
            return ["Solution must include an 'allocations' object."]

        violations: list[str] = []
        vector_values: list[float] = []
        for option in self.options:
            if option.name not in allocations:
                violations.append(f"Missing allocation for option '{option.name}'.")
                continue
            value = allocations[option.name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                violations.append(f"Allocation for option '{option.name}' must be numeric.")
                continue
            numeric = float(value)
            vector_values.append(numeric)
            if numeric < option.min_allocation - 1e-6:
                violations.append(f"Allocation for '{option.name}' is below its minimum bound.")
            if numeric > option.max_allocation + 1e-6:
                violations.append(f"Allocation for '{option.name}' exceeds its maximum bound.")

        if len(vector_values) == len(self.options):
            total_allocated = float(np.sum(np.array(vector_values, dtype=float)))
            if abs(total_allocated - self.budget) > 1e-4:
                violations.append("Total allocation must equal the available budget.")

        return violations

    def describe_solution(self, solution: Mapping[str, Any]) -> str:
        allocations = solution.get("allocations", {})
        if not isinstance(allocations, Mapping):
            return "Invalid allocation payload"
        ordered = sorted(allocations.items(), key=lambda item: float(item[1]), reverse=True)
        fragments = [f"{name}={value:,.2f}" for name, value in ordered]
        return ", ".join(fragments)
