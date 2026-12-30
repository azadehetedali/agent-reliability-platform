# Security model

**Status:** design principles. Repository and CI hygiene are in place. Of the M1 controls, read-only tools with validated input and limits on result size, tool calls and model calls are implemented. The rest are planned.

## Main assumption

A model can be wrong or manipulated, so its output is a request and never an authorization. Prompts guide behavior. Code enforces the rules.

## Trust boundaries

| Source | Trust | Handling |
|---|---|---|
| Repository code and configuration | Trusted | Reviewed changes |
| User request | Untrusted | Validated; cannot widen permissions |
| Tool results, including logs | Untrusted | Treated as data, limited in size |
| Model output | Untrusted | Validated against a schema before use |
| Expected outcomes | Restricted | Available only to evaluation code |

Logs deserve particular care. In a real system, an attacker may control part of a log line and use it to plant instructions for the agent.

## Controls by milestone

| Control | Milestone |
|---|---|
| Read-only tools with typed, validated input | M1 |
| Limits on result size and number of tool and model calls | M1 |
| Agent code cannot import expected outcomes (enforced by a test) | M2 |
| Evaluators for forbidden tools and call limits | M2 |
| Permissions checked in the tool layer | M4 |
| Human approval, tied to the exact action proposed | M4 |
| Approved actions run at most once | M4 |
| Authentication for the deployed agent | M5 |

## Secrets and external services

- Keys are kept in a local `.env` file that Git ignores. `.env.example` contains no real values.
- CI needs no secrets and has read-only repository access. Its actions are pinned to exact commits.
- Model providers, and LangSmith when tracing is enabled, receive run content. Only synthetic data may be used.
- Tracing is off by default and stays off in tests and CI.

## Out of scope

The project never connects to real production systems or performs real remediation. It is not a general-purpose security product.
