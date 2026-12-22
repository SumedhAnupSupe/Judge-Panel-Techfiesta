from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1.rubrics import _ensure_editable, _ensure_versionable, _response
from app.models.enums import EvaluationRound, RubricStatus
from app.schemas.rubric import CriterionCreate, CriterionReorder, CriterionUpdate


def test_rubric_max_total_is_calculated_from_active_criteria_only() -> None:
    rubric_id = uuid4()
    rubric = SimpleNamespace(
        id=rubric_id,
        round=EvaluationRound.ONLINE,
        version=1,
        status=RubricStatus.DRAFT,
        criteria=[
            SimpleNamespace(
                id=uuid4(), rubric_id=rubric_id, name="Innovation",
                description="Originality", max_marks=Decimal("20.00"),
                order_index=0, is_active=True,
            ),
            SimpleNamespace(
                id=uuid4(), rubric_id=rubric_id, name="Presentation",
                description="Clarity", max_marks=Decimal("10.00"),
                order_index=1, is_active=False,
            ),
            SimpleNamespace(
                id=uuid4(), rubric_id=rubric_id, name="Execution",
                description="Working prototype", max_marks=Decimal("30.00"),
                order_index=2, is_active=True,
            ),
        ],
    )

    response = _response(rubric)

    assert response.max_total == Decimal("50.00")
    assert [item.order_index for item in response.criteria] == [0, 1, 2]


def test_frozen_rubric_cannot_be_modified() -> None:
    with pytest.raises(HTTPException) as error:
        _ensure_editable(SimpleNamespace(status=RubricStatus.FROZEN))
    assert error.value.status_code == 409


def test_draft_rubric_is_editable() -> None:
    _ensure_editable(SimpleNamespace(status=RubricStatus.DRAFT))


def test_only_frozen_rubrics_can_be_versioned() -> None:
    with pytest.raises(HTTPException) as error:
        _ensure_versionable(SimpleNamespace(status=RubricStatus.DRAFT, criteria=[]))
    assert error.value.status_code == 409


def test_version_source_requires_at_least_one_active_criterion() -> None:
    inactive = SimpleNamespace(is_active=False)
    rubric = SimpleNamespace(status=RubricStatus.FROZEN, criteria=[inactive])
    with pytest.raises(HTTPException) as error:
        _ensure_versionable(rubric)
    assert error.value.status_code == 422


def test_frozen_rubric_with_active_criteria_can_be_versioned() -> None:
    rubric = SimpleNamespace(
        status=RubricStatus.FROZEN,
        criteria=[SimpleNamespace(is_active=True)],
    )
    _ensure_versionable(rubric)


def test_criterion_requires_positive_max_marks() -> None:
    with pytest.raises(ValueError):
        CriterionCreate(name="Design", max_marks=Decimal("0"))


def test_criterion_name_is_trimmed_and_cannot_be_blank() -> None:
    assert CriterionCreate(name="  Design  ", max_marks=Decimal("10")).name == "Design"
    with pytest.raises(ValueError):
        CriterionCreate(name="   ", max_marks=Decimal("10"))


def test_reorder_payload_requires_uuid_values() -> None:
    first, second = uuid4(), uuid4()
    payload = CriterionReorder(criterion_ids=[first, second])
    assert payload.criterion_ids == [first, second]


def test_reorder_payload_cannot_be_empty() -> None:
    with pytest.raises(ValueError):
        CriterionReorder(criterion_ids=[])


def test_criterion_update_rejects_explicit_null_for_non_nullable_fields() -> None:
    with pytest.raises(ValueError, match="Fields cannot be null: name"):
        CriterionUpdate.model_validate({"name": None})


def test_criterion_update_allows_omitted_fields() -> None:
    update = CriterionUpdate.model_validate({"is_active": False})
    assert update.model_dump(exclude_unset=True) == {"is_active": False}

def test_version_copy_preserves_criteria_values_and_order_without_reusing_rows() -> None:
    source_id, target_id = uuid4(), uuid4()
    source = SimpleNamespace(
        criteria=[
            SimpleNamespace(
                name="Presentation", description="Clarity", max_marks=Decimal("10.00"),
                order_index=1, is_active=False,
            ),
            SimpleNamespace(
                name="Innovation", description="Originality", max_marks=Decimal("20.00"),
                order_index=0, is_active=True,
            ),
        ]
    )

    from app.api.v1.rubrics import _copy_criteria

    copied = _copy_criteria(source, target_id)

    assert [item.name for item in copied] == ["Innovation", "Presentation"]
    assert [item.order_index for item in copied] == [0, 1]
    assert [item.is_active for item in copied] == [True, False]
    assert all(item.rubric_id == target_id for item in copied)
    assert all(item.rubric_id != source_id for item in copied)
    assert [item.max_marks for item in copied] == [Decimal("20.00"), Decimal("10.00")]
