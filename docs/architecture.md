# Architecture

**Status:** M1 is in progress. Scenario loading and the five investigation tools are implemented. The agent and its command line are tested with a scripted model, but not yet with a real one. Every other component below is planned, and details will change as milestones are built.

## Overview

```mermaid
flowchart LR
    S[Scenario data] --> E[Environment]
    E --> T[Typed tools]
    T <--> A[Agent]
    A --> R[Run record<br/>report, tool calls, usage]
    R --> V[Evaluators]
    G[Expected outcomes] --> V
    V --> L[Results]
    L -. M3 .-> LS[LangSmith adapter]
```

There is deliberately no path from expected outcomes to the agent.

## Components

| Component | Responsibility | Must not |
|---|---|---|
| Environment | Load scenario data and answer queries about it | Expose expected outcomes |
| Tools | Validate input, enforce permissions and limits, return typed results with evidence IDs | Contain model logic |
| Agent | Choose tools, interpret results, produce a report | Access scenario files directly |
| Workflow (M4) | Control order, state, approval and recovery | Reimplement the agent |
| Evaluation core | Run scenarios, record behavior, score it | Import agent frameworks |
| LangSmith adapter (M3) | Publish datasets and results | Contain scoring rules |

These will be modules in one Python package. Splitting into several packages is not justified yet.

## Key interfaces

**Investigation report** (agent output): faulty service (where the cause lies, not where symptoms appear), cause category, explanation, claims with cited evidence IDs, confidence, alternatives considered, missing evidence and recommended remediation. The cause category comes from a fixed list that includes `undetermined`. Missing evidence means data that was needed but unavailable, not a check that found no problem. Remediation is advice only.

Confidence describes how well the cause is established, not how much evidence was collected:

| Level | Meaning |
|---|---|
| High | Timing fits, a mechanism links cause to effect, and alternatives are ruled out |
| Medium | Timing fits, but the mechanism or an alternative is unresolved |
| Low | Only a correlation |

**Run record** (evaluation input): the report, each tool call with its arguments and result, any errors, token usage, latency and the versions used. An evaluator sees only this record and the expected outcome, so it can score any agent that produces one.

**Evidence ID:** every log line, metric and change has a stable ID. Linking claims to IDs lets evaluators check citations individually.

## Preventing answer leakage

- Expected outcomes live in a separate location with a separate loader.
- An automated test will prevent agent and tool code from importing that loader.
- The agent sees opaque scenario IDs. Names such as `bad-config` would reveal the answer.
- Expected outcomes never appear in prompts, tool results or agent traces.

## Provisional M4 workflow

M1 uses LangChain's `create_agent`. M4 wraps that agent in a small LangGraph workflow, where approval and recovery need explicit control.

```mermaid
flowchart TD
    V[Validate request] --> I[Investigate<br/>existing agent]
    I --> C[Verify evidence]
    C -->|gaps, retries left| I
    C -->|no action, or retries used| F[Finalize]
    C -->|action proposed| H{Human approval}
    H -->|rejected| F
    H -->|approved| X[Execute once]
    X --> F
```

Only the investigation step uses a model. When LangGraph resumes after an interrupt, it reruns that node from the start. The action is therefore a separate step after approval, with an idempotency key to prevent duplicates. All actions are simulated.

## Technology

| Choice | Status |
|---|---|
| Python 3.13, uv, pytest, Ruff, mypy, Pydantic | In use |
| LangChain | In use for the tools and agent |
| OpenAI models | Supported by the command line; not yet run |
| LangSmith | Tracing in M1; experiments in M3 |
| LangGraph workflow | Planned for M4 |
| FastAPI, Docker, vector storage, OpenTelemetry, MCP, other evaluation frameworks | Deferred until a milestone needs them |

## MVP scope

M1 and M2: five read-only tools, one agent, three scenarios, code-based evaluators, a simple baseline and a command-line interface. The MVP has no simulator, running services, user interface or real actions.
