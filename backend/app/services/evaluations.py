from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.v1.rubrics import get_applicable_frozen_rubric
from app.models import (
    Assignment,
    Criterion,
    Evaluation,
    EvaluationAudit,
    EvaluationMark,
    Rubric,
    Team,
)
from app.models.enums import AuditAction, AuditActorType, EvaluationStatus
from app.schemas.evaluation import EvaluationDraftRequest

MONEY_QUANTUM = Decimal("0.01")


def _score(value: Decimal | int | str) -> Decimal:
    try:
        return Decimal(str(value)).quantize(MONEY_QUANTUM)
    except (InvalidOperation, ValueError) as exc:
        raise HTTPException(
            status_code=422,
            detail="Marks must be numeric with at most 2 decimals",
        ) from exc


def _active_criteria(rubric: Rubric) -> list[Criterion]:
    return sorted(
        (item for item in rubric.criteria if item.is_active),
        key=lambda item: item.order_index,
    )


def _max_total(rubric: Rubric) -> Decimal:
    return sum(
        (item.max_marks for item in _active_criteria(rubric)), Decimal("0")
    ).quantize(MONEY_QUANTUM)


def _load_assignment(db: Session, assignment_id: UUID, *, for_update: bool = False) -> Assignment:
    statement = (
        select(Assignment)
        .options(
            joinedload(Assignment.team).joinedload(Team.problem_statement),
            joinedload(Assignment.judge),
            selectinload(Assignment.evaluation).selectinload(Evaluation.marks),
            selectinload(Assignment.evaluation).selectinload(Evaluation.rubric).selectinload(Rubric.criteria),
        )
        .where(Assignment.id == assignment_id)
    )
    if for_update:
        statement = statement.with_for_update(of=Assignment)
    assignment = db.scalar(statement)
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment


load_assignment = _load_assignment


def load_evaluation(db: Session, evaluation_id: UUID, *, for_update: bool = False) -> Evaluation:
    statement = (
        select(Evaluation)
        .options(
            joinedload(Evaluation.assignment).joinedload(Assignment.team).joinedload(Team.problem_statement),
            joinedload(Evaluation.assignment).joinedload(Assignment.judge),
            joinedload(Evaluation.rubric).selectinload(Rubric.criteria),
            selectinload(Evaluation.marks).joinedload(EvaluationMark.criterion),
            selectinload(Evaluation.audit_events),
        )
        .where(Evaluation.id == evaluation_id)
    )
    if for_update:
        statement = statement.with_for_update(of=Evaluation)
    evaluation = db.scalar(statement)
    if evaluation is None:
        raise HTTPException(status_code=404, detail="Evaluation not found")
    return evaluation


def evaluation_for_assignment(db: Session, assignment_id: UUID) -> Evaluation | None:
    return db.scalar(
        select(Evaluation)
        .options(
            joinedload(Evaluation.rubric).selectinload(Rubric.criteria),
            selectinload(Evaluation.marks).joinedload(EvaluationMark.criterion),
        )
        .where(Evaluation.assignment_id == assignment_id)
    )


def _validate_marks(
    rubric: Rubric, incoming: dict[UUID, Decimal | None]
) -> dict[UUID, Decimal | None]:
    criteria = {criterion.id: criterion for criterion in _active_criteria(rubric)}
    for criterion_id, value in incoming.items():
        if criterion_id not in criteria:
            raise HTTPException(
                status_code=422,
                detail=f"Criterion {criterion_id} is not active in this evaluation's rubric",
            )
        if value is not None:
            normalized = _score(value)
            if normalized < 0 or normalized > _score(criteria[criterion_id].max_marks):
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"Marks for criterion {criterion_id} must be between 0 and "
                        f"{criteria[criterion_id].max_marks}"
                    ),
                )
            incoming[criterion_id] = normalized
    return incoming


def _recalculate(evaluation: Evaluation) -> None:
    active = {criterion.id: criterion for criterion in _active_criteria(evaluation.rubric)}
    evaluation.total_score = sum(
        (mark.marks for mark in evaluation.marks if mark.criterion_id in active), Decimal("0")
    ).quantize(MONEY_QUANTUM)
    evaluation.max_total = _max_total(evaluation.rubric)


def _audit(
    db: Session,
    evaluation: Evaluation,
    *,
    actor_id: UUID | None,
    actor_type: AuditActorType,
    action: AuditAction,
    reason: str | None,
    old_values: dict | None,
    new_values: dict | None,
) -> None:
    db.add(
        EvaluationAudit(
            evaluation_id=evaluation.id,
            actor_id=actor_id,
            actor_type=actor_type,
            action=action,
            reason=reason,
            old_values=old_values,
            new_values=new_values,
        )
    )


def _ensure_editable(evaluation: Evaluation) -> None:
    if evaluation.status == EvaluationStatus.SUBMITTED:
        raise HTTPException(
            status_code=409,
            detail="Submitted evaluations are read-only; ask an admin to reopen",
        )


def create_or_get_draft(db: Session, assignment_id: UUID) -> Evaluation:
    assignment = _load_assignment(db, assignment_id, for_update=True)
    if assignment.evaluation is not None:
        return load_evaluation(db, assignment.evaluation.id)
    rubric = get_applicable_frozen_rubric(db, assignment.round)
    evaluation = Evaluation(
        assignment_id=assignment.id,
        rubric_id=rubric.id,
        status=EvaluationStatus.DRAFT,
        total_score=Decimal("0"),
        max_total=_max_total(rubric),
    )
    db.add(evaluation)
    db.flush()
    _audit(
        db,
        evaluation,
        actor_id=assignment.judge_id,
        actor_type=AuditActorType.JUDGE,
        action=AuditAction.DRAFT_SAVED,
        reason="Evaluation draft created.",
        old_values=None,
        new_values={"status": EvaluationStatus.DRAFT.value},
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = evaluation_for_assignment(db, assignment_id)
        if existing is None:
            raise HTTPException(
                status_code=409, detail="Evaluation was created concurrently; retry"
            ) from None
        return load_evaluation(db, existing.id)
    return load_evaluation(db, evaluation.id)


def save_draft(
    db: Session,
    evaluation_id: UUID,
    data: EvaluationDraftRequest,
    *,
    actor_id: UUID,
) -> Evaluation:
    evaluation = load_evaluation(db, evaluation_id, for_update=True)
    _ensure_editable(evaluation)
    incoming = _validate_marks(
        evaluation.rubric,
        {item.criterion_id: item.marks for item in data.marks},
    )
    old_values = {
        "status": evaluation.status.value,
        "total_score": str(evaluation.total_score),
        "marks": {str(mark.criterion_id): str(mark.marks) for mark in evaluation.marks},
    }
    existing = {mark.criterion_id: mark for mark in evaluation.marks}
    for criterion_id, value in incoming.items():
        if value is None:
            if criterion_id in existing:
                db.delete(existing[criterion_id])
        elif criterion_id in existing:
            existing[criterion_id].marks = value
        else:
            evaluation.marks.append(EvaluationMark(criterion_id=criterion_id, marks=value))
    if "comments" in data.model_fields_set:
        evaluation.comments = data.comments.strip() if data.comments is not None else None
    evaluation.updated_at = datetime.now(UTC)
    db.flush()
    _recalculate(evaluation)
    _audit(
        db,
        evaluation,
        actor_id=actor_id,
        actor_type=AuditActorType.JUDGE,
        action=AuditAction.MARKS_UPDATED,
        reason=None,
        old_values=old_values,
        new_values={
            "status": evaluation.status.value,
            "total_score": str(evaluation.total_score),
            "marks": {str(mark.criterion_id): str(mark.marks) for mark in evaluation.marks},
        },
    )
    db.commit()
    return load_evaluation(db, evaluation.id)


def submit_evaluation(db: Session, evaluation_id: UUID, *, actor_id: UUID) -> Evaluation:
    evaluation = load_evaluation(db, evaluation_id, for_update=True)
    _ensure_editable(evaluation)
    active = _active_criteria(evaluation.rubric)
    marks = {mark.criterion_id: mark for mark in evaluation.marks}
    missing = [criterion.name for criterion in active if criterion.id not in marks]
    if missing:
        raise HTTPException(
            status_code=422, detail=f"Missing marks for: {', '.join(missing)}"
        )
    _validate_marks(
        evaluation.rubric,
        {criterion_id: mark.marks for criterion_id, mark in marks.items()},
    )
    old_status = evaluation.status
    old_submitted_at = evaluation.submitted_at
    _recalculate(evaluation)
    evaluation.status = EvaluationStatus.SUBMITTED
    evaluation.submitted_at = datetime.now(UTC)
    _audit(
        db,
        evaluation,
        actor_id=actor_id,
        actor_type=AuditActorType.JUDGE,
        action=(
            AuditAction.RESUBMITTED
            if old_status == EvaluationStatus.REOPENED
            else AuditAction.SUBMITTED
        ),
        reason=None,
        old_values={
            "status": old_status.value,
            "submitted_at": old_submitted_at.isoformat() if old_submitted_at else None,
        },
        new_values={
            "status": evaluation.status.value,
            "submitted_at": evaluation.submitted_at.isoformat(),
        },
    )
    db.commit()
    return load_evaluation(db, evaluation.id)


def reopen_evaluation(
    db: Session, evaluation_id: UUID, *, actor_id: UUID, reason: str
) -> Evaluation:
    evaluation = load_evaluation(db, evaluation_id, for_update=True)
    reason = reason.strip()
    if not reason:
        raise HTTPException(status_code=422, detail="A non-empty reopen reason is required")
    if evaluation.status != EvaluationStatus.SUBMITTED:
        raise HTTPException(status_code=409, detail="Only submitted evaluations can be reopened")
    evaluation.status = EvaluationStatus.REOPENED
    _audit(
        db,
        evaluation,
        actor_id=actor_id,
        actor_type=AuditActorType.ADMIN,
        action=AuditAction.REOPENED,
        reason=reason,
        old_values={"status": EvaluationStatus.SUBMITTED.value},
        new_values={"status": EvaluationStatus.REOPENED.value},
    )
    db.commit()
    return load_evaluation(db, evaluation.id)


def count_monitoring(db: Session, *, round=None) -> dict[str, int]:
    statement = select(Assignment.id, Evaluation.status).outerjoin(
        Evaluation, Evaluation.assignment_id == Assignment.id
    )
    if round is not None:
        statement = statement.where(Assignment.round == round)
    rows = db.execute(statement).all()
    states = [
        status_value.value if status_value is not None else "not_started"
        for _, status_value in rows
    ]
    return {
        "expected": len(states),
        "pending": sum(state != EvaluationStatus.SUBMITTED.value for state in states),
        "not_started": states.count("not_started"),
        "drafts": states.count(EvaluationStatus.DRAFT.value),
        "submitted": states.count(EvaluationStatus.SUBMITTED.value),
        "reopened": states.count(EvaluationStatus.REOPENED.value),
        "incomplete": sum(
            state
            in {"not_started", EvaluationStatus.DRAFT.value, EvaluationStatus.REOPENED.value}
            for state in states
        ),
    }
