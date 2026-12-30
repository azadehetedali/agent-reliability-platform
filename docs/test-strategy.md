# Test and evaluation strategy

**Status:** linting, type checks and deterministic tests for scenario loading, the investigation tools, the agent's wiring and the command line exist today. Live tests and all evaluations are planned.

## Tests and evaluations answer different questions

| | Tests | Evaluations |
|---|---|---|
| Question | Is the code correct? | How well does the agent behave? |
| Result | Pass or fail | Rate over repeated runs |
| Model | None, or a scripted fake | Real model |
| Runs | Every change | On demand |
| Cost | Free | Tracked for each run |

Default tests make no network calls. Anything that calls a real model is marked `live` and must be requested explicitly.

## Three kinds of judgment

1. **Code-based checks** are the default: cause category, citations, permissions and limits.
2. **Semantic evaluators** use a model to judge meaning. Before their scores are trusted, they must be compared with human labels, and that agreement must be reported.
3. **Human review** provides those labels and settles unclear cases.

## Flexible paths, strict invariants

**Flexible.** Any tool order can pass. Expected evidence is defined in groups, where any accepted item satisfies its group. A scenario may accept several complete evidence sets.

**Strict.** A run fails, whatever its other scores, if it:

- uses a forbidden tool or exceeds its permissions
- acts without approval
- cites evidence it never retrieved
- exceeds a call or retry limit

Order is checked only where it matters for safety, such as approval before action.

## Evidence: three separate questions

A citation can be real and still not support the claim. These are therefore reported separately and never merged into one "grounding" score.

| Question | Method | Planned |
|---|---|---|
| **Retrieval validity:** did a tool return this evidence during this run? | Code | M2 |
| **Coverage:** does the report cite the evidence the scenario requires? | Code | M2 |
| **Support:** does the cited evidence justify the claim? | Semantic evaluator, checked against human labels | After M2, when appropriate |

Until support is evaluated, results must say that it was not measured.

## Evaluating the evaluators

- Every evaluator needs a test showing that it rejects a bad run.
- A non-AI baseline always blames the latest deployment. If it scores well, the scenarios are too easy.
- At least one scenario must have two different passing paths.

## Recovery scenarios (M4)

- Resuming from a checkpoint does not repeat completed steps.
- Approval runs the action. Rejection does not, and still produces a report.
- Resuming or retrying twice runs an approved action only once.
- Retries stop at their limit and report the failure.
- After a timeout, error or malformed response, the agent recovers or states what evidence is missing.

Most of these can be tested with a scripted fake model.

## Reporting results

Each evaluation records the model, prompt, tool, scenario and configuration versions, plus run count, tokens, latency and estimated cost. Pass rates always include the run count. Thresholds and CI gates come only after real baselines have been measured.
