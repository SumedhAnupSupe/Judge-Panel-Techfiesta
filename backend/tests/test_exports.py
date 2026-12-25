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
