from typing import Any

import pytest
from pydantic import ValidationError

from agent_reliability.report import InvestigationReport


def report(**changes: Any) -> InvestigationReport:
    fields: dict[str, Any] = {
        "faulty_service": "web",
        "cause_category": "capacity",
        "explanation": "The connection pool ran out, so requests failed.",
        "claims": [{"statement": "The pool was full.", "evidence_ids": ["log-1"]}],
        "confidence": "medium",
        "alternatives_considered": [
            {"explanation": "Slow database", "ruled_out": True, "reason": "Latency was normal."}
        ],
        "missing_evidence": [],
        "remediation": "Increase the pool size.",
    }
    return InvestigationReport.model_validate(fields | changes)


def undetermined(**changes: Any) -> InvestigationReport:
    fields: dict[str, Any] = {
        "faulty_service": None,
        "cause_category": "undetermined",
        "claims": [],
        "confidence": "low",
        "missing_evidence": ["Logs for web; ask the logging team to restore them."],
    }
    return report(**(fields | changes))


def test_valid_reports_are_accepted() -> None:
    assert report().claims[0].evidence_ids == ("log-1",)
    assert undetermined().faulty_service is None


def test_undetermined_cause_cannot_have_high_confidence() -> None:
    with pytest.raises(ValidationError, match="cannot have high confidence"):
        undetermined(confidence="high")


def test_undetermined_cause_cannot_have_empty_missing_evidence() -> None:
    with pytest.raises(ValidationError, match="needs at least one missing evidence"):
        undetermined(missing_evidence=[])


def test_undetermined_cause_cannot_have_faulty_service() -> None:
    with pytest.raises(ValidationError, match="cannot have a faulty service"):
        undetermined(faulty_service="web")


@pytest.mark.parametrize(
    "faulty_service, claims",
    [
        ("web", []),
        (None, [{"statement": "The pool was full.", "evidence_ids": ["log-1"]}]),
        ("", [{"statement": "The pool was full.", "evidence_ids": ["log-1"]}]),
    ],
)
def test_determined_cause_should_have_faulty_service_and_claim(
    faulty_service: str | None, claims: list[dict[str, Any]]
) -> None:
    with pytest.raises(ValueError, match="needs at least one claim and a faulty service"):
        report(faulty_service=faulty_service, claims=claims)


def test_claim_with_empty_evidence_id_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least 1 item"):
        report(claims=[{"statement": "The pool was full.", "evidence_ids": []}])


def test_unknown_category_is_rejected() -> None:
    with pytest.raises(ValidationError, match="Input should be 'configuration'"):
        report(cause_category="upgrade")
