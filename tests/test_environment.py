import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from agent_reliability.environment import ScenarioError, load_scenario

SCENARIOS = Path(__file__).parent.parent / "scenarios"


@pytest.fixture
def scenario_copy(tmp_path: Path) -> Path:
    return Path(shutil.copytree(SCENARIOS / "s-001", tmp_path / "scenario"))


def edit_first(path: Path, **changes: Any) -> None:
    records = json.loads(path.read_text())
    records[0] |= changes
    path.write_text(json.dumps(records))


@pytest.mark.parametrize("directory", sorted(SCENARIOS.iterdir()), ids=lambda d: d.name)
def test_every_scenario_loads(directory: Path) -> None:
    scenario = load_scenario(directory)
    assert scenario.info.id == directory.name
    assert scenario.logs and scenario.metrics and scenario.changes and scenario.health


def test_missing_file_is_named(scenario_copy: Path) -> None:
    (scenario_copy / "logs.json").unlink()
    with pytest.raises(ScenarioError, match=r"logs\.json"):
        load_scenario(scenario_copy)


@pytest.mark.parametrize(
    ("file", "changes", "message"),
    [
        ("logs.json", {"level": "LOUD"}, "level"),
        ("logs.json", {"timestamp": "2026-11-18T13:31:12"}, "timezone"),
        ("logs.json", {"extra": 1}, "extra"),
        ("logs.json", {"id": "chg-101"}, "duplicate evidence IDs"),
        ("logs.json", {"service": "shipping"}, "unknown services"),
        ("services.json", {"depends_on": ["shipping"]}, "unknown services"),
        ("changes.json", {"kind": "configuration"}, "value_to"),
        ("metrics.json", {"error_rate_percent": 101}, "error_rate_percent"),
    ],
)
def test_invalid_data_is_rejected(
    scenario_copy: Path, file: str, changes: dict[str, Any], message: str
) -> None:
    edit_first(scenario_copy / file, **changes)
    with pytest.raises(ScenarioError, match=message):
        load_scenario(scenario_copy)
