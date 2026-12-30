# Agent Reliability & Evaluation Platform

An AI agent can give the right answer once and the wrong one on the next run. It can also reach the right answer from evidence it never looked at, or take an action nobody approved. This project aims to measure those behaviors systematically.

It is designed in three parts:

- **An evaluation platform** that runs an agent repeatedly against known scenarios and scores its outcomes, evidence, safety and cost.
- **An incident investigation agent**, the first agent to be evaluated. It diagnoses simulated production incidents using read-only, typed tools.
- **A synthetic incident environment** that supplies reproducible logs, metrics, dependencies and change history.

All operational data is synthetic.

## Status

**Early development.** The project foundation is in place, and the investigation tools are built and tested without a model. The agent is wired together and tested with a scripted model, but it has not yet run with a real one. There is no evaluator yet.

| Capability | Status |
|---|---|
| Architecture, security and test design | Initial version written |
| Python package, linting, type checks, CI configuration | Implemented |
| Investigation agent and tools | In progress (M1): draft data for one scenario, its loader, all five tools and a command line work; the agent is tested only with a scripted model |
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

No API keys are needed for the steps above. Tests that call real models will be marked `live` and excluded by default.

### Running an investigation

This calls a real model, which costs money. Copy `.env.example` to `.env`, add your OpenAI key and choose a model that supports tool calling:

```bash
uv run --env-file .env agent-reliability investigate scenarios/s-001 --model openai:MODEL
```

It prints each tool call with the evidence it returned, the tokens used and the final report. LangSmith tracing stays off unless `LANGSMITH_TRACING` is `true`.

## Documentation

- [Architecture](docs/architecture.md)
- [Test and evaluation strategy](docs/test-strategy.md)
- [Security model](docs/security-model.md)
- [Proposed scenarios](docs/scenarios.md)
- [Decision records](docs/decisions/README.md)

## License

[MIT](LICENSE)
