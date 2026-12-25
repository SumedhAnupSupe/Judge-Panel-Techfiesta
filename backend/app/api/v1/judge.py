from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.rubrics import get_applicable_frozen_rubric
from app.core.dependencies import (
    Principal,
    get_authorized_assignment,
    require_judge,
)
from app.database.session import get_db
from app.models import Assignment, Evaluation
from app.schemas.evaluation import EvaluationResponse
from app.schemas.judge import JudgeAssignmentResponse
from app.services.evaluation_views import evaluation_response, judge_assignment_response
from app.services.evaluations import (
    create_or_get_draft,
    load_assignment,
)

router = APIRouter(prefix="/judge", tags=["Judge"])
VALID_STATUSES = {"not_started", "draft", "submitted", "reopened"}


def _validate_status(value: str | None) -> None:
    if value is not None and value not in VALID_STATUSES:
        raise HTTPException(
            status_code=422,
            detail="status must be not_started, draft, submitted, or reopened",
        )


@router.get("/assignments", response_model=list[JudgeAssignmentResponse])
def list_judge_assignments(
    status_filter: str | None = Query(default=None, alias="status"),
    principal: Principal = Depends(require_judge),
    db: Session = Depends(get_db),
):
    _validate_status(status_filter)
    statement = select(Assignment.id).where(Assignment.judge_id == principal.id)
    if status_filter == "not_started":
        statement = statement.outerjoin(Evaluation).where(Evaluation.id.is_(None))
    elif status_filter in {"draft", "submitted", "reopened"}:
        statement = statement.join(Evaluation).where(Evaluation.status == status_filter)
    assignment_ids = db.scalars(statement.order_by(Assignment.created_at, Assignment.id)).all()
    result = []
    for assignment_id in assignment_ids:
        assignment = load_assignment(db, assignment_id)
        evaluation = assignment.evaluation
        rubric = (
            evaluation.rubric
            if evaluation is not None
            else get_applicable_frozen_rubric(db, assignment.round)
        )
        result.append(judge_assignment_response(assignment, rubric=rubric, evaluation=evaluation))
    return result


@router.get("/assignments/{assignment_id}", response_model=JudgeAssignmentResponse)
def get_judge_assignment(
    assignment: Assignment = Depends(get_authorized_assignment),
    principal: Principal = Depends(require_judge),
    db: Session = Depends(get_db),
):
    assignment = load_assignment(db, assignment.id)
    evaluation = assignment.evaluation
    rubric = (
        evaluation.rubric
        if evaluation is not None
        else get_applicable_frozen_rubric(db, assignment.round)
    )
    return judge_assignment_response(assignment, rubric=rubric, evaluation=evaluation)


@router.post(
    "/assignments/{assignment_id}/draft",
    response_model=EvaluationResponse,
    status_code=201,
)
def open_assignment_draft(
    assignment: Assignment = Depends(get_authorized_assignment),
    principal: Principal = Depends(require_judge),
    db: Session = Depends(get_db),
):
    evaluation = create_or_get_draft(db, assignment.id)
    return evaluation_response(evaluation)
