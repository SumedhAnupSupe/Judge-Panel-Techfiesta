from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1.rubrics import (
    _ensure_activatable,
    _ensure_editable,
    _ensure_freezable,
    _ensure_versionable,
    _response,
    get_applicable_frozen_rubric,
)
from app.models.enums import EvaluationRound, RubricStatus
from app.schemas.rubric import CriterionCreate, CriterionReorder, CriterionUpdate


def _rubric(status: RubricStatus, *, active_criteria: int = 1):
    criteria = [
        SimpleNamespace(is_active=index < active_criteria)
        for index in range(active_criteria + 1)
    ]
    return SimpleNamespace(status=status, criteria=criteria)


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


@pytest.mark.parametrize("status", [RubricStatus.DRAFT, RubricStatus.ACTIVE])
def test_draft_and_active_rubrics_are_editable(status: RubricStatus) -> None:
    _ensure_editable(SimpleNamespace(status=status))


def test_only_draft_rubrics_can_be_activated() -> None:
    with pytest.raises(HTTPException) as error:
        _ensure_activatable(_rubric(RubricStatus.ACTIVE))
    assert error.value.status_code == 409


def test_rubric_with_no_active_criteria_cannot_be_activated() -> None:
    with pytest.raises(HTTPException) as error:
        _ensure_activatable(_rubric(RubricStatus.DRAFT, active_criteria=0))
    assert error.value.status_code == 422


def test_draft_with_active_criteria_can_be_activated() -> None:
    _ensure_activatable(_rubric(RubricStatus.DRAFT))


def test_only_active_rubrics_can_be_frozen() -> None:
    with pytest.raises(HTTPException) as error:
        _ensure_freezable(_rubric(RubricStatus.DRAFT))
    assert error.value.status_code == 409


def test_active_rubric_with_no_active_criteria_cannot_be_frozen() -> None:
    with pytest.raises(HTTPException) as error:
        _ensure_freezable(_rubric(RubricStatus.ACTIVE, active_criteria=0))
    assert error.value.status_code == 422


def test_active_rubric_with_active_criteria_can_be_frozen() -> None:
    _ensure_freezable(_rubric(RubricStatus.ACTIVE))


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


def test_applicable_rubric_requires_a_frozen_version() -> None:
    class EmptySession:
        def scalar(self, statement):
            return None

    with pytest.raises(HTTPException) as error:
        get_applicable_frozen_rubric(EmptySession(), EvaluationRound.ONLINE)
    assert error.value.status_code == 409


def test_applicable_rubric_returns_the_selected_frozen_version() -> None:
    expected = SimpleNamespace(id=uuid4(), version=3, status=RubricStatus.FROZEN)

    class Session:
        def scalar(self, statement):
            sql = str(statement)
            assert "rubrics.status" in sql
            assert "rubrics.round" in sql
            assert "ORDER BY rubrics.version DESC" in sql
            return expected

    assert get_applicable_frozen_rubric(Session(), EvaluationRound.OFFLINE) is expected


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
    from app.api.v1.rubrics import _copy_criteria

    target_id = uuid4()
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

    copied = _copy_criteria(source, target_id)

    assert [item.name for item in copied] == ["Innovation", "Presentation"]
    assert [item.order_index for item in copied] == [0, 1]
    assert [item.is_active for item in copied] == [True, False]
    assert all(item.rubric_id == target_id for item in copied)
    assert [item.max_marks for item in copied] == [Decimal("20.00"), Decimal("10.00")]
