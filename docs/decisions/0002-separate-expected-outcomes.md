# 0002: Separate expected outcomes from agent-visible data

**Status:** Accepted, 2026-12-25. Not yet implemented.

## Context

If an agent can see the answer, its evaluation is meaningless. Leaks can be subtle: a scenario name, a filename or trace metadata may be enough.

## Options

1. **One file per scenario, with the answer filtered out.** Convenient, but one mistake leaks it.
2. **Separate files and loaders.** Slightly more to maintain, with a boundary that can be tested.
3. **Separate processes or repositories.** Strongest isolation, but too much for synthetic data at this stage.

## Decision

Option 2. The agent sees only opaque scenario IDs, and an automated test will stop agent and tool code from importing the expected-outcome loader.

## Consequences

- Tests must check that each scenario and its expected outcome stay in step.
- An import test does not stop an agent that can read files or run code. Revisit this decision before adding either ability.
- The repository is public, so future models could be trained on its scenarios. Strong results on published scenarios should be read with that in mind.
