"""Load and validate the scenario data that an agent may investigate.

Expected outcomes never belong here. See docs/decisions/0002-separate-expected-outcomes.md.
"""

from collections import Counter
from pathlib import Path
from typing import Annotated, Any, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    model_validator,
)

LogLevel = Literal["INFO", "WARN", "ERROR"]


class ScenarioError(Exception):
    """Scenario data is missing or invalid."""


class Record(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Evidence(Record):
    """A record with a stable ID that a report can cite."""

    id: str
    service: str


class Service(Evidence):
    description: str
    depends_on: tuple[str, ...]


class HealthCheck(Evidence):
    checked_at: AwareDatetime
    status: Literal["healthy", "degraded", "down"]
    detail: str


class Deployment(Evidence):
    kind: Literal["deployment"]
    timestamp: AwareDatetime
    summary: str
    version_from: str
    version_to: str


class ConfigurationChange(Evidence):
    kind: Literal["configuration"]
    timestamp: AwareDatetime
    summary: str
    key: str
    value_from: str
    value_to: str


Change = Annotated[Deployment | ConfigurationChange, Field(discriminator="kind")]


class MetricPoint(Evidence):
    timestamp: AwareDatetime
    requests_per_minute: float = Field(ge=0)
    error_rate_percent: float = Field(ge=0, le=100)
    latency_p95_ms: float = Field(ge=0)


class LogEntry(Evidence):
    timestamp: AwareDatetime
    level: LogLevel
    message: str
    request_id: str | None


class ScenarioInfo(Record):
    id: str
    request: str
    window_start: AwareDatetime
    window_end: AwareDatetime

    @model_validator(mode="after")
    def check_window(self) -> Self:
        if self.window_start >= self.window_end:
            raise ValueError("window_start must be before window_end")
        return self


class Scenario(Record):
    info: ScenarioInfo
    services: tuple[Service, ...]
    health: tuple[HealthCheck, ...] = ()
    changes: tuple[Change, ...] = ()
    metrics: tuple[MetricPoint, ...] = ()
    logs: tuple[LogEntry, ...] = ()

    @property
    def service_names(self) -> frozenset[str]:
        return frozenset(s.service for s in self.services)

    @model_validator(mode="after")
    def check_references(self) -> Self:
        evidence: list[Evidence] = [
            *self.services,
            *self.health,
            *self.changes,
            *self.metrics,
            *self.logs,
        ]
        duplicates = sorted(i for i, n in Counter(e.id for e in evidence).items() if n > 1)
        if duplicates:
            raise ValueError(f"duplicate evidence IDs: {duplicates}")

        referenced = {e.service for e in evidence} | {
            d for s in self.services for d in s.depends_on
        }
        unknown = sorted(referenced - self.service_names)
        if unknown:
            raise ValueError(f"unknown services: {unknown}")
        return self


def _read(path: Path, schema: Any) -> Any:
    try:
        return TypeAdapter(schema).validate_json(path.read_bytes())
    except (OSError, ValidationError) as error:
        raise ScenarioError(f"Cannot load {path}: {error}") from error


def load_scenario(directory: Path) -> Scenario:
    """Load one scenario directory, or raise ScenarioError naming the problem."""
    parts = {
        "info": _read(directory / "scenario.json", ScenarioInfo),
        "services": _read(directory / "services.json", tuple[Service, ...]),
        "health": _read(directory / "health.json", tuple[HealthCheck, ...]),
        "changes": _read(directory / "changes.json", tuple[Change, ...]),
        "metrics": _read(directory / "metrics.json", tuple[MetricPoint, ...]),
        "logs": _read(directory / "logs.json", tuple[LogEntry, ...]),
    }
    try:
        return Scenario(**parts)
    except ValidationError as error:
        raise ScenarioError(f"Inconsistent scenario in {directory}: {error}") from error
