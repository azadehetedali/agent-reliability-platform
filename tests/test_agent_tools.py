import json
from datetime import UTC, datetime, timedelta
from inspect import getdoc
from typing import Any

import pytest
from langchain.tools import BaseTool

from agent_reliability import tools
from agent_reliability.agent_tools import build_tools
from agent_reliability.environment import (
    ConfigurationChange,
    HealthCheck,
    LogEntry,
    MetricPoint,
    Scenario,
    ScenarioInfo,
    Service,
)

START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
WINDOW = {"start": "2026-01-01T12:00:00Z", "end": "2026-01-01T13:00:00Z"}

SCENARIO = Scenario(
    info=ScenarioInfo(
        id="test", request="?", window_start=START, window_end=START + timedelta(hours=1)
    ),
    services=(Service(id="svc-web", service="web", description="", depends_on=()),),
    health=(HealthCheck(id="hlt-1", service="web", checked_at=START, status="healthy", detail=""),),
    changes=(
        ConfigurationChange(
            id="chg-1",
            service="web",
            kind="configuration",
            timestamp=START,
            summary="",
            key="TIMEOUT",
            value_from="30",
            value_to="60",
        ),
    ),
    metrics=(
        MetricPoint(
            id="met-1",
            service="web",
            timestamp=START,
            requests_per_minute=100,
            error_rate_percent=0.5,
            latency_p95_ms=200,
        ),
    ),
    logs=(
        LogEntry(
            id="log-1",
            service="web",
            timestamp=START,
            level="ERROR",
            message="Request failed",
            request_id=None,
        ),
        LogEntry(
            id="log-2",
            service="web",
            timestamp=START,
            level="INFO",
            message="Request completed",
            request_id=None,
        ),
    ),
)

ARGUMENTS = {
    "search_logs": {"service", "start", "end", "level", "text"},
    "list_changes": {"service", "start", "end"},
    "get_metrics": {"service", "start", "end"},
    "get_health": {"service"},
    "get_dependencies": {"service"},
}


def by_name() -> dict[str, BaseTool]:
    return {t.name: t for t in build_tools(SCENARIO)}


def call(name: str, **arguments: Any) -> Any:
    return json.loads(by_name()[name].invoke(arguments))


def test_agent_gets_exactly_the_expected_tools() -> None:
    assert by_name().keys() == ARGUMENTS.keys()


@pytest.mark.parametrize("name", ARGUMENTS)
def test_model_sees_the_docstring_and_arguments_but_not_the_scenario(name: str) -> None:
    built = by_name()[name]
    assert built.description == getdoc(getattr(tools, name))
    assert built.args.keys() == ARGUMENTS[name]


def test_search_logs_passes_on_its_filters_and_returns_json() -> None:
    by_level = call("search_logs", service="web", level="ERROR", **WINDOW)
    by_text = call("search_logs", service="web", text="completed", **WINDOW)
    assert [e["id"] for e in by_level["entries"]] == ["log-1"]
    assert [e["id"] for e in by_text["entries"]] == ["log-2"]


@pytest.mark.parametrize(
    ("name", "evidence_id"), [("list_changes", "chg-1"), ("get_metrics", "met-1")]
)
def test_time_range_tools_return_their_own_records(name: str, evidence_id: str) -> None:
    result = call(name, service="web", **WINDOW)
    assert [e["id"] for e in result["entries"]] == [evidence_id]


@pytest.mark.parametrize("name", ["list_changes", "get_metrics"])
def test_time_range_tools_pass_on_start_and_end(name: str) -> None:
    later = {"start": "2026-01-01T12:30:00Z", "end": "2026-01-01T13:00:00Z"}
    assert call(name, service="web", **later)["status"] == "no_data"


def test_get_health_returns_the_check() -> None:
    assert call("get_health", service="web")["check"]["id"] == "hlt-1"


def test_get_dependencies_returns_the_service() -> None:
    assert call("get_dependencies", service="web")["service"]["id"] == "svc-web"


@pytest.mark.parametrize("name", ARGUMENTS)
def test_errors_are_returned_as_json(name: str) -> None:
    window = WINDOW if "start" in ARGUMENTS[name] else {}
    assert call(name, service="webb", **window)["status"] == "unknown_service"
