"""JSON input loading utilities."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from optkit.exceptions import InputValidationError


def load_json_file(path: str | Path) -> dict[str, Any]:
    """Load and validate a JSON file into a mapping."""

    json_path = Path(path)
    if not json_path.exists():
        raise InputValidationError(f"Input file not found: {json_path}")
    try:
        payload = json.loads(json_path.read_text())
    except json.JSONDecodeError as exc:
        raise InputValidationError(f"Invalid JSON in {json_path}: {exc.msg}") from exc
    if not isinstance(payload, dict):
        raise InputValidationError(f"Top-level JSON payload in {json_path} must be an object.")
    return payload
