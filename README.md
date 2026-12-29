# Agent Reliability & Evaluation Platform

An AI agent can give the right answer once and the wrong one on the next run. It can also reach the right answer from evidence it never looked at, or take an action nobody approved. This project aims to measure those behaviors systematically.

It is designed in three parts:

- **An evaluation platform** that runs an agent repeatedly against known scenarios and scores its outcomes, evidence, safety and cost.
- **An incident investigation agent**, the first agent to be evaluated. It diagnoses simulated production incidents using read-only, typed tools.
- **A synthetic incident environment** that supplies reproducible logs, metrics, dependencies and change history.

All operational data is synthetic.

## Status

**Early development.** The project foundation is in place, and the first investigation tools are being built and tested without a model. There is no working agent or evaluator yet.

| Capability | Status |
|---|---|
| Architecture, security and test design | Initial version written |
| Python package, linting, type checks, CI configuration | Implemented |
| Investigation agent and tools | In progress (M1): draft data for one scenario, its loader, log search and change listing work; other tools and the agent do not exist yet |
| Evaluation core with three scenarios | Planned (M2) |
| Experiment tracking and model comparison | Planned (M3) |
| Human approval, resumption and failure recovery | Planned (M4) |

See the [roadmap](ROADMAP.md) for scope and later milestones.

## Design principles

- **Score outcomes, not paths.** Any reasonable investigation route can pass. Safety rules are strict.
- **Check with code first.** Model-based judging is used only where code cannot decide.
- **Keep answers away from the agent.** Expected outcomes are stored and loaded separately from the data the agent can query.
- **Report rates, not anecdotes.** Results come from repeated runs and include the run count.

## Development setup

Requires [uv](https://docs.astral.sh/uv/), which installs Python 3.13 if needed.

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

No API keys are needed. Tests that call real models will be marked `live` and excluded by default.

## Documentation

- [Architecture](docs/architecture.md)
- [Test and evaluation strategy](docs/test-strategy.md)
- [Security model](docs/security-model.md)
- [Proposed scenarios](docs/scenarios.md)
- [Decision records](docs/decisions/README.md)

## License

[MIT](LICENSE)
