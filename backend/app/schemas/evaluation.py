from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import EvaluationRound, EvaluationStatus


class CriterionMarkInput(BaseModel):
    criterion_id: UUID
    marks: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)


class EvaluationDraftRequest(BaseModel):
    marks: list[CriterionMarkInput] = Field(default_factory=list)
    comments: str | None = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def unique_criteria(self):
        ids = [item.criterion_id for item in self.marks]
        if len(ids) != len(set(ids)):
            raise ValueError("Each criterion may appear only once")
        return self


class EvaluationSubmitRequest(BaseModel):
    confirm: Literal[True]


class CriterionScoreResponse(BaseModel):
    id: UUID
    name: str
    description: str
    max_marks: Decimal
    marks: Decimal | None
    is_active: bool
    order_index: int


class EvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    assignment_id: UUID
    rubric_id: UUID
    rubric_version: int
    round: EvaluationRound
    status: EvaluationStatus
    total_score: Decimal
    max_total: Decimal
    comments: str | None
    submitted_at: datetime | None
    updated_at: datetime
    marks: list[CriterionScoreResponse]


class AuditEventResponse(BaseModel):
    id: UUID
    actor_id: UUID | None
    actor_type: str
    action: str
    reason: str | None
    old_values: dict | None
    new_values: dict | None
    created_at: datetime


class EvaluationDetailResponse(EvaluationResponse):
    assignment_external_id: str | None
    judge_id: UUID
    judge_name: str
    team_id: UUID
    team_external_id: str
    team_name: str
    college: str
    domain: str
    problem_statement_title: str | None
    problem_statement_description: str | None
    submission_url: str | None
    presentation_url: str | None
    audit_history: list[AuditEventResponse] = Field(default_factory=list)
