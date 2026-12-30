"""The structured report an investigation returns.

Field names and descriptions are part of the prompt: the model reads them when filling this in.
"""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

CauseCategory = Literal["configuration", "code_defect", "dependency", "capacity", "undetermined"]
Confidence = Literal["high", "medium", "low"]


class Claim(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    statement: str = Field(description="One factual finding that supports the diagnosis.")
    evidence_ids: tuple[str, ...] = Field(
        min_length=1,
        description="IDs of the records that show this. Use only IDs returned by a tool.",
    )


class Alternative(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    explanation: str = Field(description="Another possible cause that was considered.")
    ruled_out: bool = Field(description="True only if evidence contradicts it.")
    reason: str = Field(description="Why it was ruled out, or what is still unresolved.")


class InvestigationReport(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    faulty_service: str | None = Field(
        description=(
            "The service where the cause lies, which may not be the one showing symptoms. "
            "Null if undetermined."
        )
    )
    cause_category: CauseCategory = Field(
        description=(
            "What went wrong, not when it was introduced. "
            "configuration: a setting has a wrong or incompatible value. "
            "code_defect: the service's own code is wrong. "
            "dependency: the service showing symptoms is fine, "
            "but one it calls is slow or failing; name that one in faulty_service. "
            "capacity: a resource such as connections or memory ran out. "
            "undetermined: the evidence does not establish a cause."
        )
    )
    explanation: str = Field(description="How the cause led to the observed symptoms.")
    claims: tuple[Claim, ...] = Field(
        description="The findings behind the diagnosis, each citing its evidence."
    )
    confidence: Confidence = Field(
        description=(
            "How well the cause is established, not how much evidence was collected. "
            "high: timing fits, a mechanism links cause to effect, and alternatives are ruled out. "
            "medium: timing fits, but the mechanism or an alternative is unresolved. "
            "low: only a correlation."
        )
    )
    alternatives_considered: tuple[Alternative, ...] = Field(
        description="Other possible causes that were checked."
    )
    missing_evidence: tuple[str, ...] = Field(
        description=(
            "Data that was needed but unavailable, and how to obtain it. Empty if nothing was "
            "missing. A check that found no problem is not missing evidence."
        )
    )
    remediation: str = Field(
        description="Recommended next steps. This is advice only; no action has been taken."
    )

    @model_validator(mode="after")
    def check_consistency(self) -> Self:
        if self.cause_category == "undetermined" and self.confidence == "high":
            raise ValueError("an undetermined cause cannot have high confidence")
        if self.cause_category == "undetermined" and not self.missing_evidence:
            raise ValueError("an undetermined cause needs at least one missing evidence")
        if self.cause_category == "undetermined" and self.faulty_service:
            raise ValueError("an undetermined cause cannot have a faulty service")
        if self.cause_category != "undetermined" and (not self.faulty_service or not self.claims):
            raise ValueError(
                "a non-undetermined cause needs at least one claim and a faulty service"
            )
        return self
