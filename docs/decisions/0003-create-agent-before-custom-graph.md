# 0003: Start with `create_agent`, then add a workflow around it

**Status:** Accepted, 2026-12-25. The `create_agent` part is implemented; the workflow is planned for M4.

## Context

LangChain's `create_agent` provides a tool-calling loop that runs on LangGraph. A custom graph gives explicit control over state, routing, approval and recovery, but needs more code and tests.

## Options

1. **Custom graph from the start.** Full control before we know what needs controlling.
2. **`create_agent` only.** Simplest. Its middleware can handle some approval and retry needs, but steps around the agent stay implicit.
3. **`create_agent` first, then a small graph that uses it as one step.** Adds control when a requirement calls for it.

## Decision

Option 3. M1 uses `create_agent`. M4 adds a workflow for evidence checks, approval, resumption and recovery, and keeps the agent as its investigation step.

## Consequences

- There is a working agent to evaluate early.
- M2 and M3 results give a baseline for judging whether the workflow helps.
- Some controls could live in either middleware or the graph. M4 must choose one place for each and explain why.
