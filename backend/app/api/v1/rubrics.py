from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.dependencies import Principal, require_admin
from app.database.session import get_db
from app.models import Criterion, Rubric
from app.models.enums import EvaluationRound, RubricStatus
from app.schemas.rubric import (
    CriterionCreate,
    CriterionReorder,
    CriterionResponse,
    CriterionUpdate,
    RubricCreate,
    RubricResponse,
)

router = APIRouter(prefix="/rubrics", tags=["Rubrics"])


def _load_rubric(db: Session, rubric_id: UUID, *, for_update: bool = False) -> Rubric:
    statement = (
        select(Rubric)
        .options(selectinload(Rubric.criteria))
        .where(Rubric.id == rubric_id)
    )
    if for_update:
        statement = statement.with_for_update()
    rubric = db.scalar(statement)
    if rubric is None:
        raise HTTPException(status_code=404, detail="Rubric not found")
    return rubric


def _ensure_editable(rubric: Rubric) -> None:
    if rubric.status not in {RubricStatus.DRAFT, RubricStatus.ACTIVE}:
        raise HTTPException(status_code=409, detail="Frozen rubrics cannot be modified")


def _ensure_has_active_criteria(rubric: Rubric) -> None:
    if not any(item.is_active for item in rubric.criteria):
        raise HTTPException(
            status_code=422,
            detail="A rubric must contain at least one active criterion",
        )


def _ensure_activatable(rubric: Rubric) -> None:
    if rubric.status != RubricStatus.DRAFT:
        raise HTTPException(
            status_code=409,
            detail="Only draft rubrics can be activated",
        )
    _ensure_has_active_criteria(rubric)


def _ensure_freezable(rubric: Rubric) -> None:
    if rubric.status != RubricStatus.ACTIVE:
        raise HTTPException(
            status_code=409,
            detail="Only active rubrics can be frozen",
        )
    _ensure_has_active_criteria(rubric)


def _ensure_versionable(rubric: Rubric) -> None:
    if rubric.status != RubricStatus.FROZEN:
        raise HTTPException(
            status_code=409,
            detail="Only frozen rubrics can be used as the source of a new version",
        )
    _ensure_has_active_criteria(rubric)


def _copy_criteria(source: Rubric, target_rubric_id: UUID) -> list[Criterion]:
    """Build independent criterion rows while preserving the source ordering and values."""
    return [
        Criterion(
            rubric_id=target_rubric_id,
            name=item.name,
            description=item.description,
            max_marks=item.max_marks,
            order_index=item.order_index,
            is_active=item.is_active,
        )
        for item in sorted(source.criteria, key=lambda item: item.order_index)
    ]


def _response(rubric: Rubric) -> RubricResponse:
    criteria = sorted(rubric.criteria, key=lambda item: item.order_index)
    max_total = sum(
        (criterion.max_marks for criterion in criteria if criterion.is_active),
        start=Decimal("0"),
    )
    return RubricResponse(
        id=rubric.id,
        round=rubric.round,
        version=rubric.version,
        status=rubric.status,
        max_total=max_total,
        criteria=[CriterionResponse.model_validate(item) for item in criteria],
    )


def get_applicable_frozen_rubric(db: Session, round: EvaluationRound) -> Rubric:
    """Return the latest frozen rubric for a round.

    Evaluation creation must persist this exact rubric ID on the evaluation;
    it must never resolve the rubric again when reading historical scores.
    """
    rubric = db.scalar(
        select(Rubric)
        .options(selectinload(Rubric.criteria))
        .where(
            Rubric.round == round,
            Rubric.status == RubricStatus.FROZEN,
        )
        .order_by(Rubric.version.desc())
        .limit(1)
    )
    if rubric is None:
        raise HTTPException(
            status_code=409,
            detail=f"No frozen rubric is available for the {round.value} round",
        )
    return rubric


@router.post("", response_model=RubricResponse, status_code=status.HTTP_201_CREATED)
def create_rubric(
    data: RubricCreate,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    latest_version = db.scalar(
        select(func.max(Rubric.version)).where(Rubric.round == data.round)
    )
    rubric = Rubric(round=data.round, version=(latest_version or 0) + 1)
    db.add(rubric)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A rubric version was created concurrently; retry the request",
        ) from None
    return _response(_load_rubric(db, rubric.id))


@router.post(
    "/{rubric_id}/versions",
    response_model=RubricResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_rubric_version(
    rubric_id: UUID,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    """Create an independent draft by copying a frozen rubric and its criteria."""
    source = _load_rubric(db, rubric_id)
    _ensure_versionable(source)

    latest_version = db.scalar(
        select(func.max(Rubric.version)).where(Rubric.round == source.round)
    )
    new_rubric = Rubric(
        round=source.round,
        version=(latest_version or 0) + 1,
        status=RubricStatus.DRAFT,
    )
    db.add(new_rubric)
    db.flush()

    db.add_all(_copy_criteria(source, new_rubric.id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A rubric version was created concurrently; retry the request",
        ) from None

    return _response(_load_rubric(db, new_rubric.id))


@router.post("/{rubric_id}/activate", response_model=RubricResponse)
def activate_rubric(
    rubric_id: UUID,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    """Move a configured draft into the active, pre-judging state."""
    rubric = _load_rubric(db, rubric_id, for_update=True)
    _ensure_activatable(rubric)
    rubric.status = RubricStatus.ACTIVE
    db.commit()
    return _response(_load_rubric(db, rubric_id))


@router.post("/{rubric_id}/freeze", response_model=RubricResponse)
def freeze_rubric(
    rubric_id: UUID,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    """Irreversibly freeze an active rubric before judging begins."""
    rubric = _load_rubric(db, rubric_id, for_update=True)
    _ensure_freezable(rubric)
    frozen_at = datetime.now(timezone.utc)
    rubric.status = RubricStatus.FROZEN
    rubric.frozen_at = frozen_at
    rubric.effective_at = frozen_at
    db.commit()
    return _response(_load_rubric(db, rubric_id))


@router.get("", response_model=list[RubricResponse])
def list_rubrics(
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    rubrics = db.scalars(
        select(Rubric).options(selectinload(Rubric.criteria)).order_by(Rubric.round, Rubric.version)
    ).all()
    return [_response(rubric) for rubric in rubrics]


@router.get("/{rubric_id}", response_model=RubricResponse)
def get_rubric(
    rubric_id: UUID,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    return _response(_load_rubric(db, rubric_id))


@router.post(
    "/{rubric_id}/criteria",
    response_model=RubricResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_criterion(
    rubric_id: UUID,
    data: CriterionCreate,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    rubric = _load_rubric(db, rubric_id, for_update=True)
    _ensure_editable(rubric)

    next_order = max((item.order_index for item in rubric.criteria), default=-1) + 1
    insertion_index = data.order_index if data.order_index is not None else next_order
    if insertion_index > len(rubric.criteria):
        raise HTTPException(
            status_code=422,
            detail="order_index must be between 0 and the current number of criteria",
        )

    # Move affected rows out of the current index range first, then back into
    # their final positions. This avoids transient collisions with a
    # (rubric_id, order_index) uniqueness constraint.
    offset = len(rubric.criteria) + 1
    affected = [
        item for item in rubric.criteria if item.order_index >= insertion_index
    ]
    for item in affected:
        item.order_index += offset
    db.flush()
    for item in affected:
        item.order_index = item.order_index - offset + 1

    criterion = Criterion(
        rubric_id=rubric.id,
        name=data.name,
        description=data.description,
        max_marks=data.max_marks,
        order_index=insertion_index,
    )
    db.add(criterion)
    db.commit()
    return _response(_load_rubric(db, rubric_id))


@router.patch(
    "/{rubric_id}/criteria/{criterion_id}",
    response_model=RubricResponse,
)
def update_criterion(
    rubric_id: UUID,
    criterion_id: UUID,
    data: CriterionUpdate,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    rubric = _load_rubric(db, rubric_id, for_update=True)
    _ensure_editable(rubric)
    criterion = next((item for item in rubric.criteria if item.id == criterion_id), None)
    if criterion is None:
        raise HTTPException(status_code=404, detail="Criterion not found in this rubric")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(criterion, field, value)
    db.commit()
    return _response(_load_rubric(db, rubric_id))


@router.put("/{rubric_id}/criteria/order", response_model=RubricResponse)
def reorder_criteria(
    rubric_id: UUID,
    data: CriterionReorder,
    db: Session = Depends(get_db),
    _: Principal = Depends(require_admin),
):
    rubric = _load_rubric(db, rubric_id, for_update=True)
    _ensure_editable(rubric)
    current_ids = {item.id for item in rubric.criteria}
    requested_ids = data.criterion_ids
    if len(requested_ids) != len(set(requested_ids)) or set(requested_ids) != current_ids:
        raise HTTPException(
            status_code=422,
            detail="criterion_ids must contain every criterion in this rubric exactly once",
        )

    by_id = {item.id: item for item in rubric.criteria}
    for index, criterion_id in enumerate(requested_ids):
        by_id[criterion_id].order_index = index
    db.commit()
    return _response(_load_rubric(db, rubric_id))
