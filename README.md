# optkit

[![CI](https://github.com/co-rtex/Optimization-Toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/co-rtex/Optimization-Toolkit/actions/workflows/ci.yml)

`optkit` is a production-style Python mini-framework for modeling, solving, validating, and comparing optimization problems through a reusable API and a polished CLI.

The project is designed to look like a serious engineering artifact rather than a one-off notebook:

- reusable problem and solver abstractions
- continuous and discrete optimization under one framework
- interchangeable heuristic and exact solver backends
- JSON-driven CLI workflows with report export
- typed result and failure models
- automated tests, linting, type checks, and CI

## Why This Project Exists

Optimization work often begins as a single script tightly coupled to one dataset and one algorithm. `optkit` shows how to turn that kind of work into a maintainable toolkit with:

- explicit interfaces
- robust input validation
- solver comparison and diagnostics
- CLI ergonomics
- extensible package structure

It is meant to demonstrate resume-quality engineering in mathematical modeling, software design, and developer experience.

## Features

- Shared `Problem` and `Solver` abstractions
- Greedy, SciPy, and PuLP solver backends
- Continuous problems and discrete scheduling in one package
- Feasibility-aware solver comparison with partial-failure reporting
- `validate`, `solve`, and `compare` CLI flows
- Human-readable console output and JSON output for automation
- JSON report export with `--output-file`
- CI quality gates using GitHub Actions, `ruff`, `mypy`, and `pytest`

## Supported Problem Types

### Budget Allocation

Allocate a fixed budget across options to maximize expected return while respecting per-option lower and upper bounds.

### Portfolio Allocation

Allocate asset weights to maximize a simple risk-adjusted return objective under full-investment and per-asset bound constraints.

### Shift Scheduling

Assign workers to shifts while minimizing labor cost plus understaffing penalty, subject to worker availability and max-shift constraints.

## Solver Backends

### `greedy`

A lightweight heuristic solver that supports all bundled problems. It is useful for fast baselines and quick what-if exploration.

### `scipy`

A constrained continuous optimizer powered by SciPy SLSQP. It supports:

- `budget_allocation`
- `portfolio_allocation`

### `pulp`

An exact mixed-integer linear programming backend powered by PuLP and CBC. It currently supports:

- `shift_scheduling`

## Architecture Overview

The package uses a `src` layout and separates concerns by responsibility:

- `src/optkit/problems/`: base abstractions and concrete problem implementations
- `src/optkit/solvers/`: solver interfaces and concrete backends
- `src/optkit/constraints/`: reusable validation helpers
- `src/optkit/metrics/`: runtime and comparison helpers
- `src/optkit/io/`: JSON loading utilities
- `src/optkit/runner.py`: orchestration for solve and compare flows
- `src/optkit/cli.py`: Typer-powered command line interface
- `examples/`: sample JSON inputs
- `tests/`: unit, integration, and CLI coverage
- `.github/workflows/ci.yml`: CI quality gates

Core public abstractions:

- `Problem`
- `ContinuousProblem`
- `Solver`
- `SolveResult`
- `SolverFailure`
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

Validate a problem input before solving:

```bash
optkit validate budget_allocation --input examples/budget_allocation.json
```

Solve a budget allocation instance with SciPy:

```bash
optkit solve budget_allocation --input examples/budget_allocation.json --solver scipy
```

Compare portfolio solvers:

```bash
optkit compare portfolio_allocation --input examples/portfolio_allocation.json --solver greedy --solver scipy
```

Export a machine-readable comparison report:

```bash
optkit compare shift_scheduling \
  --input examples/shift_scheduling.json \
  --solver greedy \
  --solver pulp \
  --output json \
  --output-file shift-report.json
```

Run the package as a module:

```bash
python3 -m optkit list-solvers
```

## Python API Example

```python
from optkit.io import load_json_file
from optkit.registry import build_problem
from optkit.runner import compare_solvers

payload = load_json_file("examples/portfolio_allocation.json")
problem = build_problem("portfolio_allocation", payload)
report = compare_solvers(problem, ["greedy", "scipy"])

best = report.best_result()
print(best.solver_name if best else "no feasible result")
print(report.to_dict())
```

## Output Contracts

- `--output table` prints human-readable summaries
- `--output json` emits structured JSON payloads
- `--output-file` is supported only with `--output json`
- `compare` returns a partial report even if some registered solvers fail
- `compare` exits with code `1` only when every requested solver attempt fails

## Benchmark Snapshot

Illustrative results from the bundled examples on this machine. Runtime numbers are machine-dependent and should be treated as directional, not contractual.

| Problem | Solver | Objective | Feasible | Runtime (s) |
| --- | --- | ---: | :---: | ---: |
| budget_allocation | greedy | 123800.00000 | yes | 0.00009 |
| budget_allocation | scipy | 123800.00000 | yes | 0.01571 |
| portfolio_allocation | greedy | 0.07906 | yes | 0.00011 |
| portfolio_allocation | scipy | 0.08129 | yes | 0.00776 |
| shift_scheduling | greedy | 550.00000 | yes | 0.00005 |
| shift_scheduling | pulp | 543.00000 | yes | 0.92584 |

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

## Adding a New Problem

To plug a new problem type into the framework:

1. Create a new problem class under `src/optkit/problems/`.
2. Implement `from_dict()`, `supported_solvers()`, `evaluate_solution()`, `describe_solution()`, and `constraint_violations()`.
3. If the problem is continuous, subclass `ContinuousProblem` and add vector conversion, bounds, initial guess, and SciPy constraints.
4. Register the problem in `src/optkit/registry.py`.
5. Add example input data and tests covering parsing, feasibility, solver execution, and CLI behavior.

## Quality Gates

The repository includes automated checks for:

- `ruff check .`
- `mypy src`
- `pytest`

The same commands run in GitHub Actions on Python `3.11`, `3.12`, and `3.13`.

## Testing

Run the full local quality suite with:

```bash
ruff check .
mypy src
pytest
```

## Design Notes

- JSON is the first-class input format for the current toolkit.
- Problem classes own objective direction through `sense = "maximize" | "minimize"`.
- Comparison reports distinguish successful solver runs from failed solver attempts.
- Shift scheduling now includes both a fast heuristic baseline and an exact MILP backend.

## Future Extensions

- Add more exact discrete problem types
- Support YAML configuration files
- Add richer visualization and benchmarking utilities
- Introduce routing, knapsack, or capacity-planning examples
- Extend JSON reports with more solver diagnostics and provenance
