from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.enums import EvaluationRound


class ReopenRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=4000)


class AdminEvaluationListItem(BaseModel):
    assignment_id: UUID
    assignment_external_id: str | None
    evaluation_id: UUID | None
    judge_id: UUID
    judge_name: str
    team_id: UUID
    team_name: str
    college: str
    domain: str
    round: EvaluationRound
    status: str
    total_score: Decimal | None
    max_total: Decimal | None


class EvaluationPage(BaseModel):
    items: list[AdminEvaluationListItem]
    total: int
    limit: int
    offset: int


class EvaluationMonitoringSummary(BaseModel):
    expected: int
    pending: int
    not_started: int
    drafts: int
    submitted: int
    reopened: int
    incomplete: int
