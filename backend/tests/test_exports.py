import json
from decimal import Decimal
from types import SimpleNamespace

from app.api.v1.exports import _decimal_text, _export_data, _json_compatible


def test_json_export_serializes_decimal_scores_as_numbers() -> None:
    payload = {
        "evaluation_total_score": Decimal("86.00"),
        "criterion_marks": [
            {"marks": Decimal("22.50"), "max_marks": Decimal("25.00")}
        ],
    }

    serialized = json.dumps(_json_compatible(payload))
    decoded = json.loads(serialized)

    assert decoded["evaluation_total_score"] == 86.0
    assert isinstance(decoded["evaluation_total_score"], float)
    assert decoded["criterion_marks"][0]["marks"] == 22.5
    assert isinstance(decoded["criterion_marks"][0]["marks"], float)


def test_csv_decimal_values_keep_two_decimal_places() -> None:
    assert _decimal_text(Decimal("86")) == "86.00"
    assert _decimal_text(Decimal("22.5")) == "22.50"


def test_export_query_uses_contract_sort_order() -> None:
    captured = {}

    class ScalarResult:
        def unique(self):
            return self

        def all(self):
            return []

    class Session:
        def scalars(self, statement):
            captured["sql"] = str(statement)
            return ScalarResult()

    data = _export_data(Session(), None)

    assert data["assignments"] == []
    assert "ORDER BY assignments.team_id, assignments.judge_id, assignments.id" in captured["sql"]


def test_export_includes_only_currently_submitted_scores_and_no_private_comments() -> None:
    from datetime import UTC, datetime
    from uuid import uuid4

    from app.models.enums import EvaluationRound, EvaluationStatus

    def assignment(status: EvaluationStatus | None, suffix: str):
        evaluation = None
        if status is not None:
            criterion_id = uuid4()
            mark = SimpleNamespace(
                criterion_id=criterion_id,
                marks=Decimal("8.50"),
                criterion=SimpleNamespace(max_marks=Decimal("10.00"), order_index=0),
            )
            evaluation = SimpleNamespace(
                status=status,
                marks=[mark],
                rubric=SimpleNamespace(version=2),
                rubric_id=uuid4(),
                total_score=Decimal("8.50"),
                max_total=Decimal("10.00"),
                submitted_at=datetime(2026, 12, 26, tzinfo=UTC),
                comments="private judge comment",
                id=uuid4(),
            )
        return SimpleNamespace(
            id=uuid4(),
            external_id=f"assignment-{suffix}",
            round=EvaluationRound.ONLINE,
            team_id=uuid4(),
            team=SimpleNamespace(external_id=f"team-{suffix}"),
            judge_id=uuid4(),
            judge=SimpleNamespace(external_id=f"judge-{suffix}"),
            evaluation=evaluation,
        )

    assignments = [
        assignment(EvaluationStatus.SUBMITTED, "submitted"),
        assignment(EvaluationStatus.DRAFT, "draft"),
        assignment(EvaluationStatus.REOPENED, "reopened"),
        assignment(None, "not-started"),
    ]

    class ScalarResult:
        def unique(self):
            return self

        def all(self):
            return assignments

    class Session:
        def scalars(self, statement):
            return ScalarResult()

    data = _export_data(Session(), None)

    assert [row["assignment_status"] for row in data["assignments"]] == [
        "submitted",
        "draft",
        "reopened",
        "not_evaluated",
    ]
    assert len(data["submitted_evaluations"]) == 1
    submitted = data["submitted_evaluations"][0]
    assert submitted["assignment_status"] == "submitted"
    assert "comments" not in submitted
    assert "comments" not in data
