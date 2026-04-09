"""Continuous portfolio-style allocation optimization problem."""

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
class Asset:
    """A single investable asset in the portfolio problem."""

    name: str
    expected_return: float
    risk: float
    min_weight: float
    max_weight: float


@dataclass(slots=True)
class PortfolioAllocationProblem(ContinuousProblem):
    """Allocate weights across assets to maximize risk-adjusted return."""

    assets: list[Asset]
    risk_aversion: float

    name: ClassVar[str] = "portfolio_allocation"
    sense: ClassVar[OptimizationSense] = "maximize"

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "PortfolioAllocationProblem":
        payload = ensure_mapping(payload, "portfolio_allocation")
        require_keys(payload, ["assets"], "portfolio_allocation")

        risk_aversion = ensure_non_negative_number(
            payload.get("risk_aversion", 0.25), "portfolio_allocation.risk_aversion"
        )
        asset_payloads = ensure_list(payload["assets"], "portfolio_allocation.assets")
        if not asset_payloads:
            raise InputValidationError(
                "portfolio_allocation.assets must contain at least one asset."
            )

        assets: list[Asset] = []
        for index, raw_asset in enumerate(asset_payloads):
            context = f"portfolio_allocation.assets[{index}]"
            asset = ensure_mapping(raw_asset, context)
            require_keys(asset, ["name", "expected_return", "risk"], context)
            name = ensure_string(asset["name"], f"{context}.name")
            expected_return = ensure_number(asset["expected_return"], f"{context}.expected_return")
            risk = ensure_non_negative_number(asset["risk"], f"{context}.risk")
            min_weight = ensure_number(
                asset.get("min_weight", 0.0), f"{context}.min_weight", minimum=0.0, maximum=1.0
            )
            max_weight = ensure_number(
                asset.get("max_weight", 1.0), f"{context}.max_weight", minimum=0.0, maximum=1.0
            )
            validate_bounds(min_weight, max_weight, context)
            assets.append(
                Asset(
                    name=name,
                    expected_return=expected_return,
                    risk=risk,
                    min_weight=min_weight,
                    max_weight=max_weight,
                )
            )

        problem = cls(assets=assets, risk_aversion=risk_aversion)
        lower_bounds = np.array([asset.min_weight for asset in assets], dtype=float)
        upper_bounds = np.array([asset.max_weight for asset in assets], dtype=float)
        fill_to_total(1.0, lower_bounds, upper_bounds)
        return problem

    @classmethod
    def supported_solvers(cls) -> tuple[str, ...]:
        return ("greedy", "scipy")

    def bounds(self) -> list[tuple[float, float]]:
        return [(asset.min_weight, asset.max_weight) for asset in self.assets]

    def initial_guess(self) -> NDArray[np.float64]:
        lowers = np.array([asset.min_weight for asset in self.assets], dtype=float)
        uppers = np.array([asset.max_weight for asset in self.assets], dtype=float)
        return fill_to_total(1.0, lowers, uppers)

    def objective_from_vector(self, vector: NDArray[np.float64]) -> float:
        returns = np.array([asset.expected_return for asset in self.assets], dtype=float)
        risks = np.array([asset.risk for asset in self.assets], dtype=float)
        expected_return = float(np.dot(vector, returns))
        risk_penalty = self.risk_aversion * float(np.dot(risks, np.square(vector)))
        return expected_return - risk_penalty

    def vector_to_solution(self, vector: NDArray[np.float64]) -> dict[str, Any]:
        weights = {
            asset.name: round(float(value), 6)
            for asset, value in zip(self.assets, vector, strict=True)
        }
        expected_return = float(
            np.dot(vector, np.array([asset.expected_return for asset in self.assets], dtype=float))
        )
        risk_penalty = self.risk_aversion * float(
            np.dot(np.array([asset.risk for asset in self.assets], dtype=float), np.square(vector))
        )
        net_score = expected_return - risk_penalty
        return {
            "weights": weights,
            "expected_return": round(expected_return, 6),
            "risk_penalty": round(risk_penalty, 6),
            "net_score": round(net_score, 6),
            "total_weight": round(float(np.sum(vector)), 6),
        }

    def solution_to_vector(self, solution: Mapping[str, Any]) -> NDArray[np.float64]:
        weights = solution.get("weights")
        if not isinstance(weights, Mapping):
            raise InputValidationError("Portfolio solutions must include a 'weights' object.")
        return np.array([float(weights[asset.name]) for asset in self.assets], dtype=float)

    def scipy_constraints(self) -> list[dict[str, Any]]:
        return [{"type": "eq", "fun": lambda x: float(np.sum(x)) - 1.0}]

    def evaluate_solution(self, solution: Mapping[str, Any]) -> float:
        vector = self.solution_to_vector(solution)
        return self.objective_from_vector(vector)

    def constraint_violations(self, solution: Mapping[str, Any]) -> list[str]:
        weights = solution.get("weights")
        if not isinstance(weights, Mapping):
            return ["Solution must include a 'weights' object."]

        violations: list[str] = []
        vector_values: list[float] = []
        for asset in self.assets:
            if asset.name not in weights:
                violations.append(f"Missing weight for asset '{asset.name}'.")
                continue
            value = weights[asset.name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                violations.append(f"Weight for asset '{asset.name}' must be numeric.")
                continue
            numeric = float(value)
            vector_values.append(numeric)
            if numeric < asset.min_weight - 1e-6:
                violations.append(f"Weight for '{asset.name}' is below its minimum bound.")
            if numeric > asset.max_weight + 1e-6:
                violations.append(f"Weight for '{asset.name}' exceeds its maximum bound.")

        if len(vector_values) == len(self.assets):
            total_weight = float(np.sum(np.array(vector_values, dtype=float)))
            if abs(total_weight - 1.0) > 1e-4:
                violations.append("Portfolio weights must sum to 1.0.")

        return violations

    def describe_solution(self, solution: Mapping[str, Any]) -> str:
        weights = solution.get("weights", {})
        if not isinstance(weights, Mapping):
            return "Invalid weight payload"
        ordered = sorted(weights.items(), key=lambda item: float(item[1]), reverse=True)
        fragments = [f"{name}={value:.2%}" for name, value in ordered]
        return ", ".join(fragments)
