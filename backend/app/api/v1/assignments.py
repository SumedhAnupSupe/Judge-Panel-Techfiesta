from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import Principal, require_admin
from app.database.session import get_db
from app.models.enums import EvaluationRound
from app.schemas.assignment import AssignmentCreate, AssignmentResponse
from app.services.assignments import create_assignment, get_assignment, list_assignments

router = APIRouter(prefix="/admin/assignments", tags=["Admin Assignments"])


@router.post("", response_model=AssignmentResponse, status_code=status.HTTP_201_CREATED)
def create_assignment_endpoint(
    data: AssignmentCreate,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    return create_assignment(db, data)


@router.get("", response_model=list[AssignmentResponse])
def list_assignments_endpoint(
    round: EvaluationRound | None = None,
    judge_id: UUID | None = None,
    team_id: UUID | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    return list_assignments(
        db,
        round=round,
        judge_id=judge_id,
        team_id=team_id,
        limit=limit,
        offset=offset,
    )


@router.get("/{assignment_id}", response_model=AssignmentResponse)
def get_assignment_endpoint(
    assignment_id: UUID,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    return get_assignment(db, assignment_id)
