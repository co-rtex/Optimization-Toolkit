"""Discrete worker-to-shift scheduling optimization problem."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, ClassVar

from optkit.constraints import (
    ensure_integer,
    ensure_list,
    ensure_mapping,
    ensure_non_negative_number,
    ensure_string,
    require_keys,
)
from optkit.exceptions import InputValidationError
from optkit.models import OptimizationSense
from optkit.problems.base import Problem


@dataclass(slots=True)
class Shift:
    """A required shift slot in the schedule."""

    name: str
    required_workers: int


@dataclass(slots=True)
class Worker:
    """A worker with availability and capacity constraints."""

    name: str
    cost_per_shift: float
    max_shifts: int
    available: set[str]


@dataclass(slots=True)
class ShiftSchedulingProblem(Problem):
    """Assign workers to shifts while minimizing labor and understaffing penalty."""

    shifts: list[Shift]
    workers: list[Worker]
    understaff_penalty: float

    name: ClassVar[str] = "shift_scheduling"
    sense: ClassVar[OptimizationSense] = "minimize"

    @classmethod
    def from_dict(cls, payload: Mapping[str, Any]) -> "ShiftSchedulingProblem":
        payload = ensure_mapping(payload, "shift_scheduling")
        require_keys(payload, ["shifts", "workers"], "shift_scheduling")

        shift_payloads = ensure_list(payload["shifts"], "shift_scheduling.shifts")
        worker_payloads = ensure_list(payload["workers"], "shift_scheduling.workers")
        if not shift_payloads:
            raise InputValidationError("shift_scheduling.shifts must contain at least one shift.")
        if not worker_payloads:
            raise InputValidationError("shift_scheduling.workers must contain at least one worker.")

        shifts: list[Shift] = []
        for index, raw_shift in enumerate(shift_payloads):
            context = f"shift_scheduling.shifts[{index}]"
            shift = ensure_mapping(raw_shift, context)
            require_keys(shift, ["name", "required_workers"], context)
            shifts.append(
                Shift(
                    name=ensure_string(shift["name"], f"{context}.name"),
                    required_workers=ensure_integer(
                        shift["required_workers"], f"{context}.required_workers", minimum=1
                    ),
                )
            )

        shift_names = {shift.name for shift in shifts}
        workers: list[Worker] = []
        for index, raw_worker in enumerate(worker_payloads):
            context = f"shift_scheduling.workers[{index}]"
            worker = ensure_mapping(raw_worker, context)
            require_keys(worker, ["name", "cost_per_shift", "max_shifts", "available"], context)
            availability = ensure_list(worker["available"], f"{context}.available")
            available_shifts = {
                ensure_string(name, f"{context}.available[]") for name in availability
            }
            unknown_shifts = sorted(available_shifts - shift_names)
            if unknown_shifts:
                raise InputValidationError(
                    f"{context}.available references unknown shifts: {', '.join(unknown_shifts)}"
                )
            workers.append(
                Worker(
                    name=ensure_string(worker["name"], f"{context}.name"),
                    cost_per_shift=ensure_non_negative_number(
                        worker["cost_per_shift"], f"{context}.cost_per_shift"
                    ),
                    max_shifts=ensure_integer(
                        worker["max_shifts"], f"{context}.max_shifts", minimum=1
                    ),
                    available=available_shifts,
                )
            )

        return cls(
            shifts=shifts,
            workers=workers,
            understaff_penalty=ensure_non_negative_number(
                payload.get("understaff_penalty", 500.0),
                "shift_scheduling.understaff_penalty",
            ),
        )

    @classmethod
    def supported_solvers(cls) -> tuple[str, ...]:
        return ("greedy", "pulp")

    def evaluate_solution(self, solution: Mapping[str, Any]) -> float:
        assignments_by_shift = self._normalize_assignments(solution)
        worker_index = {worker.name: worker for worker in self.workers}
        total_cost = 0.0
        understaffed_slots = 0
        for shift in self.shifts:
            assigned_workers = assignments_by_shift.get(shift.name, [])
            total_cost += sum(
                worker_index[name].cost_per_shift
                for name in assigned_workers
                if name in worker_index
            )
            understaffed_slots += max(0, shift.required_workers - len(assigned_workers))
        return total_cost + self.understaff_penalty * understaffed_slots

    def constraint_violations(self, solution: Mapping[str, Any]) -> list[str]:
        assignments_by_shift = self._normalize_assignments(solution, allow_invalid=True)
        violations: list[str] = []
        shift_names = {shift.name for shift in self.shifts}
        worker_index = {worker.name: worker for worker in self.workers}
        worker_loads: Counter[str] = Counter()

        for shift_name, assigned_workers in assignments_by_shift.items():
            if shift_name not in shift_names:
                violations.append(f"Unknown shift in solution: '{shift_name}'.")
                continue
            if len(assigned_workers) != len(set(assigned_workers)):
                violations.append(f"Shift '{shift_name}' includes duplicate worker assignments.")
            for worker_name in assigned_workers:
                worker = worker_index.get(worker_name)
                if worker is None:
                    violations.append(f"Unknown worker in solution: '{worker_name}'.")
                    continue
                if shift_name not in worker.available:
                    violations.append(
                        f"Worker '{worker_name}' is not available for shift '{shift_name}'."
                    )
                worker_loads[worker_name] += 1

        for worker in self.workers:
            if worker_loads[worker.name] > worker.max_shifts:
                violations.append(
                    f"Worker '{worker.name}' exceeds max shifts ({worker.max_shifts})."
                )

        for shift in self.shifts:
            assigned_count = len(assignments_by_shift.get(shift.name, []))
            if assigned_count < shift.required_workers:
                shortfall = shift.required_workers - assigned_count
                violations.append(
                    f"Shift '{shift.name}' is understaffed by {shortfall} worker(s)."
                )

        return violations

    def describe_solution(self, solution: Mapping[str, Any]) -> str:
        assignments_by_shift = self._normalize_assignments(solution, allow_invalid=True)
        fragments = []
        for shift in self.shifts:
            assigned = assignments_by_shift.get(shift.name, [])
            if assigned:
                fragments.append(f"{shift.name}: {', '.join(assigned)}")
            else:
                fragments.append(f"{shift.name}: open")
        return " | ".join(fragments)

    def build_solution(
        self,
        assignments_by_shift: Mapping[str, list[str]],
    ) -> dict[str, Any]:
        """Build a normalized structured solution payload."""

        worker_loads: Counter[str] = Counter()
        total_labor_cost = 0.0
        unfilled: dict[str, int] = {}
        worker_index = {worker.name: worker for worker in self.workers}

        assignments: list[dict[str, Any]] = []
        for shift in self.shifts:
            workers = list(assignments_by_shift.get(shift.name, []))
            assignments.append({"shift": shift.name, "workers": workers})
            unfilled[shift.name] = max(0, shift.required_workers - len(workers))
            for worker_name in workers:
                worker_loads[worker_name] += 1
                worker = worker_index.get(worker_name)
                if worker is not None:
                    total_labor_cost += worker.cost_per_shift

        return {
            "assignments": assignments,
            "unfilled": unfilled,
            "worker_loads": dict(worker_loads),
            "total_labor_cost": round(total_labor_cost, 6),
            "understaffed_slots": int(sum(unfilled.values())),
        }

    def _normalize_assignments(
        self,
        solution: Mapping[str, Any],
        *,
        allow_invalid: bool = False,
    ) -> dict[str, list[str]]:
        assignments = solution.get("assignments")
        if not isinstance(assignments, list):
            if allow_invalid:
                return {}
            raise InputValidationError(
                "Shift scheduling solutions must include an 'assignments' list."
            )

        normalized: dict[str, list[str]] = {}
        for index, raw_assignment in enumerate(assignments):
            if not isinstance(raw_assignment, Mapping):
                if allow_invalid:
                    continue
                raise InputValidationError(f"Assignment at index {index} must be an object.")
            shift_name = raw_assignment.get("shift")
            workers = raw_assignment.get("workers", [])
            if not isinstance(shift_name, str):
                if allow_invalid:
                    continue
                raise InputValidationError(
                    f"Assignment at index {index} must include a shift name."
                )
            if not isinstance(workers, list) or any(
                not isinstance(worker, str) for worker in workers
            ):
                if allow_invalid:
                    normalized[shift_name] = []
                    continue
                raise InputValidationError(
                    f"Assignment for shift '{shift_name}' must include a list of worker names."
                )
            normalized[shift_name] = list(workers)
        return normalized
