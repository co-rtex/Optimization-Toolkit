# optkit

[![CI](https://github.com/co-rtex/Optimization-Toolkit/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/co-rtex/Optimization-Toolkit/actions/workflows/ci.yml?query=branch%3Amain)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**A typed Python framework and CLI for modeling, validating, solving, and comparing continuous and discrete optimization problems.**

`optkit` provides reusable problem and solver contracts instead of coupling each optimization model to a one-off script. Bundled examples cover budget allocation, portfolio allocation, and shift scheduling across heuristic, nonlinear, and mixed-integer backends.

## Why It Exists

Optimization code often mixes input parsing, constraints, solver setup, validation, and reporting in one file. That makes it hard to compare methods, explain failures, or add a new problem without rewriting the surrounding workflow.

`optkit` separates those responsibilities so a problem can declare its objective and constraints once, then run through compatible solvers with consistent feasibility checks and output contracts.

## Key Features

- Shared `Problem`, `ContinuousProblem`, and `Solver` abstractions
- Typed success and failure models
- Greedy baselines, SciPy SLSQP, and PuLP/CBC backends
- Continuous allocation and discrete scheduling problems in one package
- Feasibility-aware solver comparison with partial-failure reporting
- JSON-driven `validate`, `solve`, and `compare` commands
- Human-readable tables and machine-readable JSON reports
- Extension points for new problem types and solver implementations
- CI across Python 3.11, 3.12, and 3.13 with Ruff, mypy, and pytest

## Architecture

```mermaid
flowchart TD
    Input[JSON input] --> Registry[Problem registry]
    Registry --> Problem[Typed problem model]
    Problem --> Solvers[Compatible solver backends]
    Solvers --> Validation[Feasibility and objective checks]
    Validation --> Report[Comparison report]
    Report --> CLI[Table or JSON output]
```

| Package | Responsibility |
| --- | --- |
| `optkit.problems` | Parse inputs, define objectives, expose constraints, and validate solutions |
| `optkit.solvers` | Implement heuristic, nonlinear, and MILP backends |
| `optkit.constraints` | Reusable validation helpers |
| `optkit.runner` | Orchestrate single-solver and comparison workflows |
| `optkit.metrics` | Runtime and comparison metadata |
| `optkit.io` | Load JSON inputs |
| `optkit.cli` | Expose stable command-line workflows |

## Supported Problems

| Problem | Goal | Compatible backends |
| --- | --- | --- |
| Budget allocation | Maximize expected return within per-option bounds and a total budget | `greedy`, `scipy` |
| Portfolio allocation | Maximize a simple risk-adjusted objective under weight constraints | `greedy`, `scipy` |
| Shift scheduling | Minimize labor cost plus understaffing penalties under availability limits | `greedy`, `pulp` |

The greedy backend provides a fast baseline. SciPy uses constrained SLSQP for continuous models, while PuLP/CBC solves the discrete scheduling model as a mixed-integer program.

## Tech Stack

- Python 3.11+
- NumPy and SciPy
- PuLP with CBC
- Typer
- pytest, mypy, and Ruff
- GitHub Actions

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
```

## CLI Examples

Inspect available models and solvers:

```bash
optkit list-problems
optkit list-solvers
```

Validate an input before solving:

```bash
optkit validate budget_allocation \
  --input examples/budget_allocation.json
```

Solve with a specific backend:

```bash
optkit solve budget_allocation \
  --input examples/budget_allocation.json \
  --solver scipy
```

Compare compatible solvers and export a report:

```bash
optkit compare shift_scheduling \
  --input examples/shift_scheduling.json \
  --solver greedy \
  --solver pulp \
  --output json \
  --output-file shift-report.json
```

## Python API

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

## Output Contract

- `--output table` prints a human-readable summary.
- `--output json` emits structured output for automation.
- `--output-file` is available with JSON output.
- `compare` preserves successful results when one requested solver fails.
- `compare` exits with code `1` only when every requested solver attempt fails.

## Adding a Problem

1. Add a problem class under `src/optkit/problems/`.
2. Implement input parsing, supported solvers, objective evaluation, solution description, and constraint validation.
3. For continuous problems, implement vector conversion, bounds, an initial guess, and SciPy constraints.
4. Register the problem in `src/optkit/registry.py`.
5. Add example data and tests for parsing, feasibility, solver behavior, and the CLI.

## Testing

```bash
ruff check .
mypy src
pytest
```

The suite covers problem parsing and validation, solver behavior, comparison semantics, JSON and table output, file export, failure handling, and CLI commands.

## Project Status

Version `0.1.0` includes the reusable framework, three problem types, three solver backends, CLI workflows, tests, and CI configuration.

Potential extensions include additional discrete models, YAML inputs, richer solver diagnostics, visualizations, and routing or capacity-planning examples.

## Repository Layout

```text
.
├── examples/              # JSON inputs for bundled problems
├── src/optkit/
│   ├── constraints/       # Shared feasibility helpers
│   ├── io/                # Input loading
│   ├── metrics/           # Runtime and comparison metadata
│   ├── problems/          # Problem contracts and implementations
│   ├── solvers/           # Solver contracts and backends
│   ├── cli.py             # Typer CLI
│   ├── registry.py        # Problem and solver registration
│   └── runner.py          # Solve and comparison orchestration
├── tests/                 # Unit and CLI tests
└── pyproject.toml         # Package and quality-tool configuration
```

## License

[MIT](LICENSE)
