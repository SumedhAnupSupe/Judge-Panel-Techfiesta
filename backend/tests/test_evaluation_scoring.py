from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.enums import EvaluationStatus
from app.schemas.evaluation import EvaluationDraftRequest
from app.services.evaluations import _recalculate, _validate_marks, count_monitoring


def _rubric():
    first = SimpleNamespace(
        id=uuid4(), name="Innovation", max_marks=Decimal("20.00"), is_active=True, order_index=0
    )
    inactive = SimpleNamespace(
        id=uuid4(), name="Legacy", max_marks=Decimal("10.00"), is_active=False, order_index=1
    )
    return SimpleNamespace(criteria=[first, inactive]), first, inactive


def test_draft_schema_rejects_duplicate_criteria() -> None:
    criterion_id = uuid4()
    with pytest.raises(ValueError, match="only once"):
        EvaluationDraftRequest(
            marks=[
                {"criterion_id": criterion_id, "marks": 1},
                {"criterion_id": criterion_id, "marks": 2},
            ]
        )


def test_mark_validation_allows_partial_marks_but_enforces_rubric_maximum() -> None:
    rubric, criterion, inactive = _rubric()
    result = _validate_marks(rubric, {criterion.id: Decimal("19.99")})
    assert result[criterion.id] == Decimal("19.99")

    with pytest.raises(HTTPException) as over_max:
        _validate_marks(rubric, {criterion.id: Decimal("20.01")})
    assert over_max.value.status_code == 422

    with pytest.raises(HTTPException) as foreign:
        _validate_marks(rubric, {inactive.id: Decimal("1")})
    assert foreign.value.status_code == 422


def test_total_is_recalculated_from_persisted_active_marks() -> None:
    rubric, criterion, _ = _rubric()
    evaluation = SimpleNamespace(
        rubric=rubric,
        marks=[SimpleNamespace(criterion_id=criterion.id, marks=Decimal("12.35"))],
        total_score=Decimal("999.99"),
        max_total=Decimal("0"),
    )

    _recalculate(evaluation)

    assert evaluation.total_score == Decimal("12.35")
    assert evaluation.max_total == Decimal("20.00")


def test_monitoring_counts_distinguish_not_started_and_reopened() -> None:
    rows = [
        (uuid4(), None),
        (uuid4(), EvaluationStatus.DRAFT),
        (uuid4(), EvaluationStatus.SUBMITTED),
        (uuid4(), EvaluationStatus.REOPENED),
    ]

    class Session:
        def execute(self, statement):
            return SimpleNamespace(all=lambda: rows)

    assert count_monitoring(Session()) == {
        "expected": 4,
        "pending": 3,
        "not_started": 1,
        "drafts": 1,
        "submitted": 1,
        "reopened": 1,
        "incomplete": 3,
    }
