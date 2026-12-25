# 0001: Keep the evaluation core independent of agent frameworks

**Status:** Accepted, 2026-12-25. Not yet implemented.

## Context

The platform should evaluate different agents, and its deterministic parts should run offline in CI. LangSmith provides datasets, experiments and result comparison, but it needs an account and network access.

## Options

1. **Build on LangSmith.** Least code, but tied to one service.
2. **Fully independent.** No external ties, but it would mean rebuilding useful comparison features.
3. **Independent core with a LangSmith adapter.** Some extra code, with both benefits.

## Decision

Option 3. The core owns the scenario format, run records and scoring. It does not import LangChain, LangGraph or LangSmith. An adapter publishes results to LangSmith.

## Consequences

- Scoring can be tested offline and reused for other agents.
- We maintain a small runner and the adapter's mapping code.
- Reuse remains a claim until a second, unrelated agent has been evaluated.
