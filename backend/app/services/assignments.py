from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import Assignment, Judge, Rubric, Team
from app.models.enums import EvaluationRound, RubricStatus
from app.schemas.assignment import AssignmentCreate


def create_assignment(db: Session, data: AssignmentCreate) -> Assignment:
    """Create an expected judge/team/round assignment without creating an evaluation."""
    judge = db.get(Judge, data.judge_id)
    if judge is None:
        raise HTTPException(status_code=404, detail="Judge not found")

    team = db.get(Team, data.team_id)
    if team is None:
        raise HTTPException(status_code=404, detail="Team not found")

    frozen_rubric = db.scalar(
        select(Rubric.id)
        .where(
            Rubric.round == data.round,
            Rubric.status == RubricStatus.FROZEN,
        )
        .order_by(Rubric.version.desc())
        .limit(1)
    )
    if frozen_rubric is None:
        raise HTTPException(
            status_code=409,
            detail=f"No frozen rubric is available for the {data.round.value} round",
        )

    assignment = Assignment(
        judge_id=judge.id,
        team_id=team.id,
        round=data.round,
        external_id=data.external_id,
    )
    db.add(assignment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An assignment with this judge/team/round or external ID already exists",
        ) from None

    return get_assignment(db, assignment.id)


def get_assignment(db: Session, assignment_id: UUID) -> Assignment:
    statement = (
        select(Assignment)
        .options(selectinload(Assignment.judge), selectinload(Assignment.team))
        .where(Assignment.id == assignment_id)
    )
    assignment = db.scalar(statement)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


def list_assignments(
    db: Session,
    *,
    round: EvaluationRound | None = None,
    judge_id: UUID | None = None,
    team_id: UUID | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Assignment]:
    statement = (
        select(Assignment)
        .options(selectinload(Assignment.judge), selectinload(Assignment.team))
        .order_by(Assignment.created_at, Assignment.id)
        .limit(limit)
        .offset(offset)
    )
    if round is not None:
        statement = statement.where(Assignment.round == round)
    if judge_id is not None:
        statement = statement.where(Assignment.judge_id == judge_id)
    if team_id is not None:
        statement = statement.where(Assignment.team_id == team_id)
    return list(db.scalars(statement).all())
