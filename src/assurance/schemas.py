from typing import Literal
from pydantic import BaseModel, Field, model_validator
Function = Literal["GOVERN", "MAP", "MEASURE", "MANAGE"]
class Claim(BaseModel):
    statement: str
    source_ids: list[str] = Field(min_length=1)
class GovernanceResponse(BaseModel):
    status: Literal["answered", "insufficient_context", "out_of_scope", "blocked", "error"]
    answer: str
    framework_functions: list[Function]
    claims: list[Claim]
    recommendations: list[str]
    limitations: list[str]
    @model_validator(mode="after")
    def check_answer(self):
        if self.status == "answered" and not self.claims: raise ValueError("Answered responses require cited claims")
        return self
class Finding(BaseModel):
    finding_id: str
    risk: str
    framework_function: Function
    framework_reference: str
    observation: str
    reported_facts: list[str]
    potential_gap: str
    finding_status: Literal["potential_gap", "control_reported", "insufficient_evidence", "not_applicable"]
    priority: Literal["high", "medium", "low", "undetermined"]
    priority_rationale: str
    evidence_status: Literal["self_reported", "insufficient_evidence", "not_applicable"]
    recommended_control: str
    required_evidence: list[str]
    source_ids: list[str] = Field(min_length=1)
class AssessmentResponse(BaseModel):
    assessment_status: Literal["potential_gaps_identified", "insufficient_context"]
    summary: str
    findings: list[Finding]
    limitations: list[str]
    @model_validator(mode="after")
    def check_findings(self):
        if self.assessment_status == "potential_gaps_identified" and not self.findings: raise ValueError("Findings required")
        return self
