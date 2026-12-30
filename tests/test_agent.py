"""Tests of the agent's wiring, using scripted model replies.

They show that the tools, prompt, report and limit are connected, not that the agent reasons well.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult
from pydantic import Field

from agent_reliability.agent import (
    MAX_TOOL_CALLS,
    SYSTEM_PROMPT,
    build_agent,
    build_user_message,
)
from agent_reliability.environment import HealthCheck, Scenario, ScenarioInfo, Service
from agent_reliability.report import InvestigationReport

START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

SCENARIO = Scenario(
    info=ScenarioInfo(
        id="test",
        request="The site is failing.",
        window_start=START,
        window_end=START + timedelta(hours=1),
    ),
    services=(Service(id="svc-web", service="web", description="", depends_on=()),),
    health=(HealthCheck(id="hlt-1", service="web", checked_at=START, status="down", detail=""),),
)

REPORT: dict[str, Any] = {
    "faulty_service": "web",
    "cause_category": "capacity",
    "explanation": "The connection pool ran out.",
    "claims": [{"statement": "The service is down.", "evidence_ids": ["hlt-1"]}],
    "confidence": "medium",
    "alternatives_considered": [],
    "missing_evidence": [],
    "remediation": "Increase the pool size.",
}


class ScriptedModel(GenericFakeChatModel):
    """Replies with fixed messages and records what the agent sent it."""

    tool_names: list[str] = Field(default_factory=list)
    requests: list[list[BaseMessage]] = Field(default_factory=list)

    def bind_tools(self, tools: Sequence[Any], **kwargs: Any) -> Any:
        self.tool_names[:] = [t.name for t in tools]
        return self

    def _generate(self, messages: list[BaseMessage], *args: Any, **kwargs: Any) -> ChatResult:
        self.requests.append(list(messages))
        return super()._generate(messages, *args, **kwargs)


def health_calls(count: int, prefix: str = "call") -> AIMessage:
    return AIMessage(
        "",
        tool_calls=[
            {"name": "get_health", "id": f"{prefix}-{n}", "args": {"service": "web"}}
            for n in range(count)
        ],
    )


def report_call(call_id: str = "report", **changes: Any) -> AIMessage:
    return AIMessage(
        "", tool_calls=[{"name": "InvestigationReport", "id": call_id, "args": REPORT | changes}]
    )


def run(*replies: AIMessage) -> tuple[ScriptedModel, dict[str, Any]]:
    model = ScriptedModel(messages=iter(replies))
    message = HumanMessage(build_user_message(SCENARIO))
    return model, dict(build_agent(model, SCENARIO).invoke({"messages": [message]}))


def health_results(state: dict[str, Any], status: str) -> list[ToolMessage]:
    return [
        m
        for m in state["messages"]
        if isinstance(m, ToolMessage) and m.name == "get_health" and m.status == status
    ]


def test_model_receives_the_prompt_request_and_tools() -> None:
    model, _ = run(report_call())
    system, user = model.requests[0]
    assert isinstance(system, SystemMessage)
    assert system.content == SYSTEM_PROMPT
    assert user.content == build_user_message(SCENARIO)
    assert {
        "search_logs",
        "list_changes",
        "get_metrics",
        "get_health",
        "get_dependencies",
    } <= set(model.tool_names)


def test_tool_results_reach_the_model_and_a_report_is_returned() -> None:
    model, state = run(health_calls(1), report_call())
    result = model.requests[1][-1]
    assert isinstance(result, ToolMessage)
    assert '"id":"hlt-1"' in str(result.content)
    assert state["structured_response"] == InvestigationReport.model_validate(REPORT)


def test_calls_over_the_limit_are_blocked_but_the_report_is_kept() -> None:
    _, state = run(health_calls(MAX_TOOL_CALLS), health_calls(1, "extra"), report_call())
    assert len(health_results(state, "success")) == MAX_TOOL_CALLS
    [blocked] = health_results(state, "error")
    assert blocked.tool_call_id == "extra-0"
    assert "limit exceeded" in str(blocked.content)
    assert isinstance(state["structured_response"], InvestigationReport)


def test_model_can_correct_an_invalid_report_after_reaching_the_limit() -> None:
    model, state = run(
        health_calls(MAX_TOOL_CALLS), report_call("invalid", claims=[]), report_call("corrected")
    )
    feedback = " ".join(str(m.content) for m in model.requests[2] if isinstance(m, ToolMessage))
    assert "needs at least one claim and a faulty service" in feedback
    assert state["structured_response"] == InvestigationReport.model_validate(REPORT)


def test_user_message_has_the_request_and_incident_window() -> None:
    assert build_user_message(SCENARIO) == (
        "Report: The site is failing.\n"
        "Incident window: 2026-01-01T12:00:00+00:00 to 2026-01-01T13:00:00+00:00"
    )
