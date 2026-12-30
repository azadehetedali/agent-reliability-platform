import json
from pathlib import Path
from typing import Any

import pytest
from langchain.messages import AIMessage
from scripted_model import ScriptedModel

from agent_reliability import cli

SCENARIO = str(Path(__file__).parent.parent / "scenarios" / "s-001")
REPORT: dict[str, Any] = {
    "faulty_service": None,
    "cause_category": "undetermined",
    "explanation": "Not enough data.",
    "claims": [],
    "confidence": "low",
    "alternatives_considered": [],
    "missing_evidence": ["Logs."],
    "remediation": "Collect logs.",
}


def reply(name: str, call_id: str, **arguments: Any) -> AIMessage:
    return AIMessage(
        "",
        tool_calls=[{"name": name, "id": call_id, "args": arguments}],
        usage_metadata={"input_tokens": 100, "output_tokens": 10, "total_tokens": 110},
    )


def run(monkeypatch: pytest.MonkeyPatch, *replies: AIMessage) -> int:
    model = ScriptedModel(messages=iter(replies))
    monkeypatch.setattr(cli, "init_chat_model", lambda name: model)
    return cli.main(["investigate", SCENARIO, "--model", "test:scripted"])


def test_prints_tool_calls_with_their_evidence_usage_and_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    window = {"start": "2026-11-18T13:30:00Z", "end": "2026-11-18T14:30:00Z"}
    code = run(
        monkeypatch,
        reply("get_health", "1", service="payment"),
        reply("get_dependencies", "2", service="payment"),
        reply("list_changes", "3", service="checkout", **window),
        reply("list_changes", "4", service="payment", **window),
        reply("get_health", "5", service="payments"),
        reply("get_metrics", "6", service="payment", start="yesterday", end="today"),
        reply("InvestigationReport", "7", **REPORT),
    )
    output = capsys.readouterr().out
    assert code == 0
    assert "Tool calls (6):" in output
    assert "get_health(service=payment) -> hlt-payment\n" in output
    assert "get_dependencies(service=payment) -> svc-payment\n" in output
    assert "-> chg-103, chg-104, chg-105\n" in output
    assert "-> no_data\n" in output
    assert "-> unknown_service: Unknown service 'payments'" in output
    assert "-> error: " in output
    assert "Tokens: 700 in, 70 out" in output
    assert json.loads(output.split("Report:\n")[1]) == REPORT


def test_no_report_is_a_failure(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(monkeypatch, AIMessage("I am not sure.")) == 1
    assert "without a report" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("scenario", "model", "hint"),
    [
        ("missing", "openai:any", "scenario.json"),
        (SCENARIO, "openai:any", "OPENAI_API_KEY"),
        (SCENARIO, "unknown-model", "model provider"),
    ],
)
def test_setup_problems_are_explained_without_a_traceback(
    scenario: str,
    model: str,
    hint: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_ADMIN_KEY", raising=False)
    assert cli.main(["investigate", scenario, "--model", model]) == 1
    assert hint in capsys.readouterr().err
