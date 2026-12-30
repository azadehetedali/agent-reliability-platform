from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from agent_reliability.environment import (
    Change,
    ConfigurationChange,
    Deployment,
    Scenario,
    ScenarioInfo,
    Service,
)
from agent_reliability.tools import MAX_ENTRIES, ChangeListResult, ToolError, list_changes

START = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)
END = START + timedelta(hours=1)


def deployment(number: int, minute: int, **changes: Any) -> Deployment:
    fields: dict[str, Any] = {
        "id": f"chg-{number}",
        "timestamp": START + timedelta(minutes=minute),
        "service": "web",
        "kind": "deployment",
        "summary": "Deployment completed",
        "version_from": "1.1.0",
        "version_to": "1.2.0",
    }
    return Deployment(**(fields | changes))


def config(number: int, minute: int, **changes: Any) -> ConfigurationChange:
    fields: dict[str, Any] = {
        "id": f"chg-{number}",
        "timestamp": START + timedelta(minutes=minute),
        "service": "web",
        "kind": "configuration",
        "summary": "configuration completed",
        "key": "TTL",
        "value_from": "100",
        "value_to": "200",
    }
    return ConfigurationChange(**(fields | changes))


def scenario(*changes: Change) -> Scenario:
    return Scenario(
        info=ScenarioInfo(id="test", request="?", window_start=START, window_end=END),
        services=(
            Service(id="svc-web", service="web", description="", depends_on=("db",)),
            Service(id="svc-db", service="db", description="", depends_on=()),
        ),
        changes=changes,
    )


def changes(data: Scenario, **query: Any) -> ChangeListResult:
    arguments: dict[str, Any] = {"service": "web", "start": START, "end": END} | query
    result = list_changes(data, **arguments)
    assert isinstance(result, ChangeListResult)
    return result


def ids(result: ChangeListResult) -> list[str]:
    return [e.id for e in result.entries]


def test_returns_only_the_service_oldest_first() -> None:
    data = scenario(config(1, 20), config(2, 10), deployment(3, 15, service="db"))
    assert ids(changes(data)) == ["chg-2", "chg-1"]


def test_time_range_includes_both_ends() -> None:
    data = scenario(config(1, 9), deployment(2, 10), deployment(3, 20), config(4, 21))
    result = changes(data, start=START + timedelta(minutes=10), end=START + timedelta(minutes=20))
    assert ids(result) == ["chg-2", "chg-3"]


def test_earlier_changes_are_counted_but_not_returned() -> None:
    data = scenario(config(1, 10), config(2, 2), deployment(3, 3))
    result = changes(data, start=START + timedelta(minutes=5))
    assert result.earlier_changes == 2
    assert ids(result) == ["chg-1"]


def test_configuration_changes_keep_their_key_and_values() -> None:
    data = scenario(config(1, 10, key="TIMEOUT", value_from="30", value_to="5s"))
    [change] = changes(data).entries
    assert isinstance(change, ConfigurationChange)
    assert (change.key, change.value_from, change.value_to) == ("TIMEOUT", "30", "5s")


@pytest.mark.parametrize(("extra", "truncated"), [(0, False), (1, True)])
def test_large_results_are_cut_and_say_so(extra: int, truncated: bool) -> None:
    count = MAX_ENTRIES + extra
    result = changes(scenario(*(deployment(n, n) for n in range(count))))
    assert len(result.entries) == MAX_ENTRIES
    assert result.total_in_window == count
    assert result.truncated is truncated
    assert result.entries[0].id == "chg-0"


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
    result = list_changes(scenario(deployment(1, 1)), **arguments)
    assert isinstance(result, ToolError)
    assert result.status == status
    assert hint in result.message


def test_returns_no_data() -> None:
    data = scenario(
        config(1, 10),
        deployment(3, 3),
    )
    assert changes(data, start=START + timedelta(minutes=20)).status == "no_data"
