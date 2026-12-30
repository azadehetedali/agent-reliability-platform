"""Tests for the tools that take only a service: get_health and get_dependencies."""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Literal

import pytest

from agent_reliability.environment import HealthCheck, Scenario, ScenarioInfo, Service
from agent_reliability.tools import (
    DependenciesResult,
    HealthResult,
    ToolError,
    ToolOutput,
    get_dependencies,
    get_health,
)

START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)


def health(
    number: int, minute: int, status: Literal["healthy", "degraded", "down"], service: str = "web"
) -> HealthCheck:
    return HealthCheck(
        id=f"hlt-{number}",
        service=service,
        checked_at=START + timedelta(minutes=minute),
        status=status,
        detail="",
    )


def scenario(*checks: HealthCheck) -> Scenario:
    return Scenario(
        info=ScenarioInfo(
            id="test", request="?", window_start=START, window_end=START + timedelta(hours=1)
        ),
        services=(
            Service(id="svc-web", service="web", description="Site", depends_on=("db",)),
            Service(id="svc-db", service="db", description="Data", depends_on=()),
        ),
        health=checks,
    )


def test_health_returns_the_latest_check_for_the_service() -> None:
    data = scenario(
        health(1, 20, "degraded"), health(2, 10, "healthy"), health(3, 30, "down", service="db")
    )
    result = get_health(data, "web")
    assert isinstance(result, HealthResult)
    assert result.status == "ok"
    assert result.check is not None
    assert (result.check.id, result.check.status) == ("hlt-1", "degraded")


def test_missing_health_check_is_no_data() -> None:
    result = get_health(scenario(health(1, 1, "healthy", service="db")), "web")
    assert isinstance(result, HealthResult)
    assert (result.status, result.check) == ("no_data", None)


@pytest.mark.parametrize(
    ("service", "evidence_id", "depends_on"), [("web", "svc-web", ("db",)), ("db", "svc-db", ())]
)
def test_dependencies_come_with_a_citable_id(
    service: str, evidence_id: str, depends_on: tuple[str, ...]
) -> None:
    result = get_dependencies(scenario(), service)
    assert isinstance(result, DependenciesResult)
    assert (result.service.id, result.service.depends_on) == (evidence_id, depends_on)


@pytest.mark.parametrize("tool", [get_health, get_dependencies])
def test_unknown_service_error_lists_known_services(
    tool: Callable[[Scenario, str], ToolOutput],
) -> None:
    result = tool(scenario(), "webb")
    assert isinstance(result, ToolError)
    assert result.status == "unknown_service"
    assert "db, web" in result.message
