"""Read-only investigation tools.

Tools return facts and leave interpretation to the agent. Expected problems, such as an unknown
service, are returned as a ToolError so the agent can correct its call.
"""

from datetime import datetime
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict

from agent_reliability.environment import (
    Change,
    HealthCheck,
    LogEntry,
    LogLevel,
    MetricPoint,
    Scenario,
    Service,
)

MAX_ENTRIES = 20


class ToolOutput(BaseModel):
    model_config = ConfigDict(frozen=True)


class ToolError(ToolOutput):
    status: Literal["unknown_service", "invalid_input"]
    message: str


class LogSearchResult(ToolOutput):
    status: Literal["ok", "no_data"]
    entries: tuple[LogEntry, ...]
    total_in_window: int
    """Entries for the service in the time range, before the level and text filters."""
    total_matches: int
    truncated: bool


class ChangeListResult(ToolOutput):
    status: Literal["ok", "no_data"]
    entries: tuple[Change, ...]
    total_in_window: int
    """Entries for the service in the time range."""
    truncated: bool
    earlier_changes: int
    """Changes to this service before start. Not included in entries."""


class MetricsResult(ToolOutput):
    status: Literal["ok", "no_data"]
    entries: tuple[MetricPoint, ...]
    total_in_window: int
    truncated: bool


class HealthResult(ToolOutput):
    status: Literal["ok", "no_data"]
    check: HealthCheck | None
    """The most recent check, or None if the service has none."""


class DependenciesResult(ToolOutput):
    status: Literal["ok"]
    service: Service


def check_service(scenario: Scenario, service: str) -> ToolError | None:
    """Return a ToolError if the service does not exist."""
    if service in scenario.service_names:
        return None
    known = ", ".join(sorted(scenario.service_names))
    return ToolError(
        status="unknown_service", message=f"Unknown service {service!r}. Known: {known}."
    )


def check_query(
    scenario: Scenario, service: str, start: datetime, end: datetime
) -> ToolError | None:
    """Return a ToolError if the service or time range is not usable."""
    if error := check_service(scenario, service):
        return error
    if start.utcoffset() is None or end.utcoffset() is None:
        return ToolError(status="invalid_input", message="start and end must include a timezone.")
    if start > end:
        return ToolError(status="invalid_input", message="start must not be after end.")
    return None


def search_logs(
    scenario: Scenario,
    service: str,
    start: datetime,
    end: datetime,
    level: LogLevel | None = None,
    text: str | None = None,
) -> LogSearchResult | ToolError:
    """Return a service's log entries between start and end (inclusive), oldest first.

    level matches exactly. text matches part of the message, ignoring case. At most
    20 are returned; if truncated is true, narrow the search to see the rest.
    """
    if error := check_query(scenario, service, start, end):
        return error
    if level is not None and level not in get_args(LogLevel):
        return ToolError(
            status="invalid_input",
            message=f"Unknown level {level!r}. Use one of: {', '.join(get_args(LogLevel))}.",
        )

    in_window = [e for e in scenario.logs if e.service == service and start <= e.timestamp <= end]
    matches = sorted(
        (
            e
            for e in in_window
            if (level is None or e.level == level)
            and (text is None or text.casefold() in e.message.casefold())
        ),
        key=lambda e: (e.timestamp, e.id),
    )
    return LogSearchResult(
        status="ok" if matches else "no_data",
        entries=tuple(matches[:MAX_ENTRIES]),
        total_in_window=len(in_window),
        total_matches=len(matches),
        truncated=len(matches) > MAX_ENTRIES,
    )


def list_changes(
    scenario: Scenario, service: str, start: datetime, end: datetime
) -> ChangeListResult | ToolError:
    """Return a service's deployments and configuration changes, oldest first.

    Covers start to end, inclusive. A change can cause problems long after it was made, so
    start can be earlier than the incident. earlier_changes counts changes made before start,
    which are not in entries; use an earlier start to see them. At most 20 are returned; if
    truncated is true, narrow the time range to see the rest.
    """
    if error := check_query(scenario, service, start, end):
        return error

    earlier = [e for e in scenario.changes if e.service == service and start > e.timestamp]
    in_window = [
        e for e in scenario.changes if e.service == service and start <= e.timestamp <= end
    ]

    sorted_in_window = sorted(
        in_window,
        key=lambda e: (e.timestamp, e.id),
    )
    return ChangeListResult(
        status="ok" if sorted_in_window else "no_data",
        entries=tuple(sorted_in_window[:MAX_ENTRIES]),
        total_in_window=len(in_window),
        truncated=len(sorted_in_window) > MAX_ENTRIES,
        earlier_changes=len(earlier),
    )


def get_metrics(
    scenario: Scenario, service: str, start: datetime, end: datetime
) -> MetricsResult | ToolError:
    """Return a service's request rate, error rate and p95 latency over time, oldest first.

    Covers start to end, inclusive. To see when behavior changed, include time before the
    problem began. At most 20 points are returned; if truncated is true, narrow the time range
    to see the rest. no_data means nothing was recorded, not that the service was healthy.
    """
    if error := check_query(scenario, service, start, end):
        return error

    in_window = sorted(
        (m for m in scenario.metrics if m.service == service and start <= m.timestamp <= end),
        key=lambda m: (m.timestamp, m.id),
    )
    return MetricsResult(
        status="ok" if in_window else "no_data",
        entries=tuple(in_window[:MAX_ENTRIES]),
        total_in_window=len(in_window),
        truncated=len(in_window) > MAX_ENTRIES,
    )


def get_health(scenario: Scenario, service: str) -> HealthResult | ToolError:
    """Return a service's most recent health check.

    It describes the service only at checked_at. Use metrics to see how it behaved earlier.
    no_data means no check was recorded, not that the service was healthy.
    """
    if error := check_service(scenario, service):
        return error

    checks = [h for h in scenario.health if h.service == service]
    latest = max(checks, key=lambda h: (h.checked_at, h.id), default=None)
    return HealthResult(status="ok" if latest else "no_data", check=latest)


def get_dependencies(scenario: Scenario, service: str) -> DependenciesResult | ToolError:
    """Return a service's description and the services it calls directly, in depends_on.

    An empty depends_on means it has no known dependencies.
    """
    if error := check_service(scenario, service):
        return error

    return DependenciesResult(
        status="ok", service=next(s for s in scenario.services if s.service == service)
    )
