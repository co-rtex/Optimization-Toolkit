# optkit

`optkit` is a production-style Python mini-framework for modeling and solving small optimization problems through a reusable API and a clean CLI.

The project is intentionally designed to look like a serious engineering artifact rather than a one-off notebook:

- reusable problem and solver abstractions
- multiple problem families under one framework
- interchangeable solver backends
- typed result objects and comparison reporting
- JSON-driven CLI workflows
- meaningful automated tests

## Why This Project Exists

Optimization code often starts as a single script tightly coupled to one use case. This project demonstrates how to turn that style of work into a maintainable toolkit with explicit interfaces, validation, reporting, and examples that scale across problem types.

It is aimed at portfolio-ready engineering work that shows:

- mathematical and optimization thinking
- careful software design
- pragmatic abstractions
- CLI usability
- testing discipline

## Features

- Continuous and discrete optimization examples under one package
- Shared `Problem` and `Solver` abstractions
- Greedy and SciPy-backed solver strategies
- Solver comparison reports with feasibility and runtime tracking
- Human-readable CLI output and JSON output for automation
- Example inputs for immediate exploration
- Pytest coverage for parsing, objectives, solvers, comparison logic, and CLI flows

## Supported Problem Types

### Budget Allocation

Allocate a fixed budget across options to maximize expected return while respecting per-option lower and upper bounds.

### Portfolio Allocation

Allocate asset weights to maximize a simple risk-adjusted return objective under full-investment and per-asset bound constraints.

### Shift Scheduling

Assign workers to shifts while minimizing labor cost plus understaffing penalty, subject to worker availability and max-shift constraints.

## Solver Backends

### `greedy`

A lightweight heuristic solver that supports all bundled problems. It is especially useful for fast baselines and the discrete scheduling example.

### `scipy`

A SciPy SLSQP-based constrained optimizer for continuous problems. It supports:

- `budget_allocation`
- `portfolio_allocation`

It intentionally does not support the discrete `shift_scheduling` example.

## Architecture Overview

The package uses a `src` layout and separates concerns by responsibility:

- `src/optkit/problems/`: base abstractions and concrete problem implementations
- `src/optkit/solvers/`: solver interfaces and concrete solver backends
- `src/optkit/constraints/`: reusable validation helpers
- `src/optkit/metrics/`: runtime and comparison helpers
- `src/optkit/io/`: JSON loading utilities
- `src/optkit/runner.py`: orchestration for solving and comparing problem instances
- `src/optkit/cli.py`: Typer-powered command line interface
- `examples/`: sample JSON inputs
- `tests/`: unit, integration, and CLI coverage

Core public abstractions:

- `Problem`
- `ContinuousProblem`
- `Solver`
- `SolveResult`
- `ComparisonReport`

## Installation

Create or activate a Python 3.11+ environment, then install the package in editable mode:

```bash
python3 -m pip install -e '.[dev]'
```

## CLI Usage

List supported problems:

```bash
optkit list-problems
```

List available solvers:

```bash
optkit list-solvers
```

Solve a budget allocation instance with SciPy:

```bash
optkit solve budget_allocation --input examples/budget_allocation.json --solver scipy
```

Compare multiple solvers on the same portfolio instance:

```bash
optkit compare portfolio_allocation --input examples/portfolio_allocation.json --solver greedy --solver scipy
```

Emit machine-readable JSON:

```bash
optkit solve shift_scheduling --input examples/shift_scheduling.json --solver greedy --output json
```

Run the package as a module:

```bash
python -m optkit list-solvers
```

## Example Input Shapes

### Budget Allocation

```json
{
  "budget": 100000,
  "options": [
    {
      "name": "search_ads",
      "expected_return": 1.35,
      "min_allocation": 10000,
      "max_allocation": 40000
    }
  ]
}
```

### Portfolio Allocation

```json
{
  "risk_aversion": 0.35,
  "assets": [
    {
      "name": "large_cap_equity",
      "expected_return": 0.11,
      "risk": 0.16,
      "min_weight": 0.1,
      "max_weight": 0.45
    }
  ]
}
```

### Shift Scheduling

```json
{
  "understaff_penalty": 300,
  "shifts": [
    {
      "name": "monday_morning",
      "required_workers": 2
    }
  ],
  "workers": [
    {
      "name": "alice",
      "cost_per_shift": 95,
      "max_shifts": 2,
      "available": ["monday_morning"]
    }
  ]
}
```

## Testing

Run the full test suite with:

```bash
pytest
```

## Design Notes

- JSON is the first-class input format for the MVP.
- Problem classes own objective direction through `sense = "maximize" | "minimize"`.
- Result comparison selects the best feasible result based on the problem's objective direction.
- Shift scheduling uses a heuristic baseline rather than integer programming to keep the MVP dependency profile simple and focused.

## Future Extensions

- Add integer-programming backends for harder discrete problems
- Support YAML configuration files
- Add richer report rendering and optional visualization utilities
- Introduce more problem types such as routing or knapsack variants
- Add richer solver diagnostics and benchmarking utilities
