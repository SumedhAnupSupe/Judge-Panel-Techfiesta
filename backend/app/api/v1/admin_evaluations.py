from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.dependencies import Principal, require_admin
from app.database.session import get_db
from app.models import Assignment, Evaluation, Team
from app.models.enums import EvaluationRound
from app.schemas.admin_evaluation import (
    AdminEvaluationListItem,
    EvaluationMonitoringSummary,
    EvaluationPage,
    ReopenRequest,
)
from app.schemas.evaluation import EvaluationDetailResponse
from app.services.evaluation_views import evaluation_detail_response
from app.services.evaluations import count_monitoring, load_evaluation, reopen_evaluation

router = APIRouter(prefix="/admin/evaluations", tags=["Admin Evaluations"])
VALID_STATUSES = {"not_started", "draft", "submitted", "reopened"}


def _filtered_statement(
    *,
    round: EvaluationRound | None,
    judge_id: UUID | None,
    team_id: UUID | None,
    domain: str | None,
    status_filter: str | None,
):
    statement = select(Assignment).outerjoin(Evaluation, Evaluation.assignment_id == Assignment.id)
    if round is not None:
        statement = statement.where(Assignment.round == round)
    if judge_id is not None:
        statement = statement.where(Assignment.judge_id == judge_id)
    if team_id is not None:
        statement = statement.where(Assignment.team_id == team_id)
    if domain is not None:
        statement = statement.join(Team, Team.id == Assignment.team_id).where(
            Team.domain == domain.strip()
        )
    if status_filter == "not_started":
        statement = statement.where(Evaluation.id.is_(None))
    elif status_filter in {"draft", "submitted", "reopened"}:
        statement = statement.where(Evaluation.status == status_filter)
    return statement


@router.get("/summary", response_model=EvaluationMonitoringSummary)
def evaluation_summary(
    round: EvaluationRound | None = None,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    return count_monitoring(db, round=round)


@router.get("", response_model=EvaluationPage)
def list_evaluations(
    round: EvaluationRound | None = None,
    judge_id: UUID | None = None,
    team_id: UUID | None = None,
    domain: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    if status_filter is not None and status_filter not in VALID_STATUSES:
        raise HTTPException(
            status_code=422,
            detail="status must be not_started, draft, submitted, or reopened",
        )
    base = _filtered_statement(
        round=round,
        judge_id=judge_id,
        team_id=team_id,
        domain=domain,
        status_filter=status_filter,
    )
    count_statement = select(func.count()).select_from(base.order_by(None).subquery())
    total = db.scalar(count_statement) or 0
    rows = db.scalars(
        base.options(
            joinedload(Assignment.judge),
            joinedload(Assignment.team),
            selectinload(Assignment.evaluation),
        )
        .order_by(Assignment.created_at, Assignment.id)
        .limit(limit)
        .offset(offset)
    ).all()
    items = [
        AdminEvaluationListItem(
            assignment_id=assignment.id,
            assignment_external_id=assignment.external_id,
            evaluation_id=assignment.evaluation.id if assignment.evaluation else None,
            judge_id=assignment.judge_id,
            judge_name=assignment.judge.name,
            team_id=assignment.team_id,
            team_name=assignment.team.name,
            college=assignment.team.college,
            domain=assignment.team.domain,
            round=assignment.round,
            status=assignment.evaluation.status.value if assignment.evaluation else "not_started",
            total_score=assignment.evaluation.total_score if assignment.evaluation else None,
            max_total=assignment.evaluation.max_total if assignment.evaluation else None,
        )
        for assignment in rows
    ]
    return EvaluationPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/{evaluation_id}", response_model=EvaluationDetailResponse)
def get_admin_evaluation(
    evaluation_id: UUID,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    return evaluation_detail_response(load_evaluation(db, evaluation_id))


@router.post("/{evaluation_id}/reopen", response_model=EvaluationDetailResponse)
def reopen_admin_evaluation(
    evaluation_id: UUID,
    data: ReopenRequest,
    principal: Principal = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return evaluation_detail_response(
        reopen_evaluation(db, evaluation_id, actor_id=principal.id, reason=data.reason)
    )
