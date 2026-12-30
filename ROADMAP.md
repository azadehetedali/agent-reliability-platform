# Roadmap

Each milestone should leave something that can be demonstrated on its own. The roadmap will be reassessed after M1, so later milestones may change.

**Status:** Done, In progress, Planned
**Commitment:** Committed, Target (agreed MVP), Provisional, Optional

| Milestone | Status | Commitment |
|---|---|---|
| M0 Foundation | Done | Committed |
| M1 Investigation agent | Done | Target |
| M2 Evaluation core | Planned | Target |
| M3 Experiments and model comparison | Planned | Provisional |
| M4 Resumable workflow, approval and recovery | Planned | Provisional |
| M5 Deployment | Planned | Provisional |
| M6 Agent harness comparison | Planned | Optional |

## M0: Foundation

- [x] Architecture, test strategy, security model and first decision records
- [x] Python package, linting, type checks and tests
- [x] CI passing on GitHub

## M1: Investigation agent

- [x] Five typed, read-only tools: logs, metrics, health, recent changes, dependencies
- [x] Limits on tool calls and model calls per run, enforced in code
- [x] An agent that investigates scenario A from the command line and returns a structured report
- [x] Optional LangSmith tracing for debugging

**Done when** the tools are fully tested without a model, a live run produces a valid report with a trace that can be inspected, and everything also works with tracing off.

## M2: Evaluation core (completes the MVP)

- Scenarios A, B and C, with expected outcomes stored separately
- Evaluators for root cause, evidence retrieval, required evidence, forbidden tools and call limits
- A non-AI baseline that always blames the latest deployment
- Repeated runs with a results summary

**Done when** every evaluator has a test showing it rejects a bad run, two different investigation paths pass the same scenario, and the baseline passes A but fails B and C.

## M3: Experiments and model comparison

- LangSmith datasets and experiments through an adapter
- Comparison across at least two model providers
- Token, latency and estimated cost reporting, and monitoring of traces

## M4: Resumable workflow, approval and recovery

- A small LangGraph workflow around the existing agent, with explicit state and conditional routing
- Checkpoints, interruption and resumption
- Human approval before any simulated action
- Scenarios for approval, rejection, resumption, duplicate actions, bounded retries and tool failures

## M5: Deployment

- The workflow served through an agent server, with authentication and secret handling

## M6: Agent harness comparison

- `create_agent` and `deepagents` compared on the same scenarios

## Later candidates

These are not scheduled:

- Semantic evaluation of whether evidence supports conclusions (may move earlier; see the [test strategy](docs/test-strategy.md#evidence-three-separate-questions))
- Configurable service simulator and a larger scenario set
- Broader prompt-injection testing
- Evaluation quality gates in CI, once credible baselines exist
- Runbook retrieval (RAG) and MCP tool integration
- A second, unrelated agent to test whether the platform is reusable
