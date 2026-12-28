from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import EvaluationRound
from app.schemas.evaluation import CriterionScoreResponse, EvaluationResponse


class JudgeAssignmentResponse(BaseModel):
    assignment_id: UUID
    assignment_external_id: str | None
    judge_id: UUID
    team_id: UUID
    team_external_id: str
    team_name: str
    college: str
    domain: str
    round: EvaluationRound
    status: str
    evaluation: EvaluationResponse | None
    rubric_id: UUID
    rubric_version: int
    rubric_max_total: Decimal
    criteria: list[CriterionScoreResponse]
    problem_statement_title: str | None
    problem_statement_description: str | None
    submission_url: str | None
    presentation_url: str | None


class JudgeAssignmentFilter(BaseModel):
    status: str | None = None
