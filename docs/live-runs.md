# Live runs

Notes from running the agent with real models. These are observations, not evaluation results: a pass rate needs repeated runs and evaluators, which are planned for M2.

## 2026-12-30: scenario A, one run

| | |
|---|---|
| Model | `gpt-6-luna` (OpenAI) |
| Code | commit `6f8f2e0`, LangChain 1.7.1 |
| Tool calls | 13 of 15 allowed |
| Tokens | 9,165 in, 1,927 out |
| Runs | 1 |

**Outcome:** the agent named the right service, cause category and mechanism, with high confidence. It checked both dependencies and earlier changes first. The report was reviewed by hand against the scenario data.

**Problems found**

- One claim cited a real log entry that did not support it. The claim was about digital orders, but the entry recorded a physical order for store pickup. That order's success also showed that the report's description of which orders failed was too broad.
- The agent cited unrelated change records to show that no earlier changes existed. Absence has no evidence ID, so the report has no good way to cite it.
- A log search returned 20 of 21 matches, and the agent did not fetch or mention the last one. It made no difference here.

**What this does not show:** how often the agent succeeds, or whether it resists a misleading explanation. Scenario A is the case where blaming the latest deployment points in the right direction.
