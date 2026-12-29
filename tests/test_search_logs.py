from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from agent_reliability.environment import LogEntry, Scenario, ScenarioInfo, Service
from agent_reliability.tools import MAX_ENTRIES, LogSearchResult, ToolError, search_logs

START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
END = START + timedelta(hours=1)


def log(number: int, minute: int, **changes: Any) -> LogEntry:
    fields: dict[str, Any] = {
        "id": f"log-{number}",
        "service": "web",
        "timestamp": START + timedelta(minutes=minute),
        "level": "INFO",
        "message": "Request completed",
        "request_id": None,
    }
    return LogEntry(**(fields | changes))


def scenario(*logs: LogEntry) -> Scenario:
    return Scenario(
        info=ScenarioInfo(id="test", request="?", window_start=START, window_end=END),
        services=(
            Service(id="svc-web", service="web", description="", depends_on=("db",)),
            Service(id="svc-db", service="db", description="", depends_on=()),
        ),
        logs=logs,
    )


def search(data: Scenario, **query: Any) -> LogSearchResult:
    arguments: dict[str, Any] = {"service": "web", "start": START, "end": END} | query
    result = search_logs(data, **arguments)
    assert isinstance(result, LogSearchResult)
    return result


def ids(result: LogSearchResult) -> list[str]:
    return [e.id for e in result.entries]


def test_returns_only_the_service_oldest_first() -> None:
    data = scenario(log(1, 20), log(2, 10), log(3, 15, service="db"))
    assert ids(search(data)) == ["log-2", "log-1"]


def test_time_range_includes_both_ends() -> None:
    data = scenario(log(1, 9), log(2, 10), log(3, 20), log(4, 21))
    result = search(data, start=START + timedelta(minutes=10), end=START + timedelta(minutes=20))
    assert ids(result) == ["log-2", "log-3"]


def test_filters_by_level_and_text() -> None:
    data = scenario(
        log(1, 1, level="ERROR", message="Upstream TIMEOUT"),
        log(2, 2, level="ERROR", message="Bad input"),
        log(3, 3, level="WARN", message="Slow, may timeout"),
    )
    assert ids(search(data, level="ERROR")) == ["log-1", "log-2"]
    assert ids(search(data, text="timeout")) == ["log-1", "log-3"]
    assert ids(search(data, level="ERROR", text="timeout")) == ["log-1"]


@pytest.mark.parametrize(("extra", "truncated"), [(0, False), (1, True)])
def test_large_results_are_cut_and_say_so(extra: int, truncated: bool) -> None:
    count = MAX_ENTRIES + extra
    result = search(scenario(*(log(n, n) for n in range(count))))
    assert len(result.entries) == MAX_ENTRIES
    assert result.total_matches == count
    assert result.truncated is truncated
    assert result.entries[0].id == "log-0"


def test_filtered_out_differs_from_no_logs_at_all() -> None:
    filtered = search(scenario(log(1, 1)), level="ERROR")
    assert (filtered.status, filtered.total_in_window) == ("no_data", 1)

    absent = search(scenario(), level="ERROR")
    assert (absent.status, absent.total_in_window) == ("no_data", 0)


@pytest.mark.parametrize(
    ("query", "status", "hint"),
    [
        ({"service": "webb"}, "unknown_service", "db, web"),
        ({"start": END, "end": START}, "invalid_input", "after end"),
        ({"start": START.replace(tzinfo=None)}, "invalid_input", "timezone"),
        ({"level": "FATAL"}, "invalid_input", "INFO, WARN, ERROR"),
    ],
)
def test_bad_queries_return_an_error_the_agent_can_act_on(
    query: dict[str, Any], status: str, hint: str
) -> None:
    arguments: dict[str, Any] = {"service": "web", "start": START, "end": END} | query
    result = search_logs(scenario(log(1, 1)), **arguments)
    assert isinstance(result, ToolError)
    assert result.status == status
    assert hint in result.message
