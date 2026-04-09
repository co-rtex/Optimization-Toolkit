from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def example_paths() -> dict[str, Path]:
    root = Path(__file__).resolve().parent.parent / "examples"
    return {
        "budget_allocation": root / "budget_allocation.json",
        "portfolio_allocation": root / "portfolio_allocation.json",
        "shift_scheduling": root / "shift_scheduling.json",
    }
