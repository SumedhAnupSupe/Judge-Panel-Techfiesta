from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.enums import EvaluationRound

ExternalId = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=120),
]


class AssignmentCreate(BaseModel):
    judge_id: UUID
    team_id: UUID
    round: EvaluationRound
    external_id: ExternalId | None = None


class AssignmentJudgeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    external_id: str
    name: str


class AssignmentTeamSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    external_id: str
    name: str
    college: str
    domain: str


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    external_id: str | None
    judge_id: UUID
    team_id: UUID
    round: EvaluationRound
    created_at: datetime
    judge: AssignmentJudgeSummary
    team: AssignmentTeamSummary


class AssignmentListFilters(BaseModel):
    round: EvaluationRound | None = None
    judge_id: UUID | None = None
    team_id: UUID | None = None
    limit: int = Field(default=100, ge=1, le=500)
    offset: int = Field(default=0, ge=0)
