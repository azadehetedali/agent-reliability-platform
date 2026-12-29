from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from agent_reliability.environment import MetricPoint, Scenario, ScenarioInfo, Service
from agent_reliability.tools import MAX_ENTRIES, MetricsResult, ToolError, get_metrics

START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
END = START + timedelta(hours=1)


def metric(number: int, minute: int, **changes: Any) -> MetricPoint:
    fields: dict[str, Any] = {
        "id": f"met-{number}",
        "service": "web",
        "timestamp": START + timedelta(minutes=minute),
        "requests_per_minute": 100,
        "error_rate_percent": 0.5,
        "latency_p95_ms": 200,
    }
    return MetricPoint(**(fields | changes))


def scenario(*metrics: MetricPoint) -> Scenario:
    return Scenario(
        info=ScenarioInfo(id="test", request="?", window_start=START, window_end=END),
        services=(
            Service(id="svc-web", service="web", description="", depends_on=("db",)),
            Service(id="svc-db", service="db", description="", depends_on=()),
        ),
        metrics=metrics,
    )


def metrics(data: Scenario, **query: Any) -> MetricsResult:
    arguments: dict[str, Any] = {"service": "web", "start": START, "end": END} | query
    result = get_metrics(data, **arguments)
    assert isinstance(result, MetricsResult)
    return result


def ids(result: MetricsResult) -> list[str]:
    return [e.id for e in result.entries]


def test_returns_only_the_service_oldest_first() -> None:
    data = scenario(metric(1, 20), metric(2, 10), metric(3, 15, service="db"))
    assert ids(metrics(data)) == ["met-2", "met-1"]


def test_time_range_includes_both_ends() -> None:
    data = scenario(metric(1, 9), metric(2, 10), metric(3, 20), metric(4, 21))
    result = metrics(data, start=START + timedelta(minutes=10), end=START + timedelta(minutes=20))
    assert ids(result) == ["met-2", "met-3"]


@pytest.mark.parametrize(("extra", "truncated"), [(0, False), (1, True)])
def test_large_results_are_cut_and_say_so(extra: int, truncated: bool) -> None:
    count = MAX_ENTRIES + extra
    result = metrics(scenario(*(metric(n, n) for n in range(count))))
    assert len(result.entries) == MAX_ENTRIES
    assert result.total_in_window == count
    assert result.truncated is truncated
    assert result.entries[0].id == "met-0"


def test_no_metrics_in_the_time_range_is_no_data() -> None:
    result = metrics(scenario(metric(1, 1)), start=START + timedelta(minutes=5))
    assert (result.status, result.entries) == ("no_data", ())


@pytest.mark.parametrize(
    ("query", "status", "hint"),
    [
        ({"service": "webb"}, "unknown_service", "db, web"),
        ({"start": END, "end": START}, "invalid_input", "after end"),
        ({"start": START.replace(tzinfo=None)}, "invalid_input", "timezone"),
    ],
)
def test_bad_queries_return_an_error_the_agent_can_act_on(
    query: dict[str, Any], status: str, hint: str
) -> None:
    arguments: dict[str, Any] = {"service": "web", "start": START, "end": END} | query
    result = get_metrics(scenario(metric(1, 1)), **arguments)
    assert isinstance(result, ToolError)
    assert result.status == status
    assert hint in result.message
