from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.models.enums import EvaluationRound
from app.schemas.assignment import AssignmentCreate
from app.services.assignments import create_assignment, get_assignment, list_assignments


def _payload():
    return AssignmentCreate(
        judge_id=uuid4(),
        team_id=uuid4(),
        round=EvaluationRound.ONLINE,
    )


def test_create_assignment_requires_existing_judge():
    data = _payload()
    db = SimpleNamespace(get=lambda model, key: None)

    with pytest.raises(HTTPException) as error:
        create_assignment(db, data)

    assert error.value.status_code == 404
    assert error.value.detail == "Judge not found"


def test_create_assignment_requires_existing_team():
    data = _payload()
    judge = SimpleNamespace(id=data.judge_id)

    def get(model, key):
        return judge if key == data.judge_id else None

    db = SimpleNamespace(get=get)

    with pytest.raises(HTTPException) as error:
        create_assignment(db, data)

    assert error.value.status_code == 404
    assert error.value.detail == "Team not found"


def test_create_assignment_requires_frozen_rubric_for_round():
    data = _payload()
    judge = SimpleNamespace(id=data.judge_id)
    team = SimpleNamespace(id=data.team_id)
    db = SimpleNamespace(
        get=lambda model, key: judge if key == data.judge_id else team,
        scalar=lambda statement: None,
    )

    with pytest.raises(HTTPException) as error:
        create_assignment(db, data)

    assert error.value.status_code == 409
    assert "online round" in error.value.detail


def test_create_assignment_persists_expected_assignment_without_evaluation():
    data = _payload()
    judge = SimpleNamespace(id=data.judge_id)
    team = SimpleNamespace(id=data.team_id)
    assignment = SimpleNamespace(
        id=uuid4(),
        judge=judge,
        team=team,
        evaluation=None,
        judge_id=data.judge_id,
        team_id=data.team_id,
        round=data.round,
        external_id=None,
    )
    calls = {"scalar": 0, "added": None, "committed": False}

    def scalar(statement):
        calls["scalar"] += 1
        if calls["scalar"] == 1:
            return uuid4()  # A frozen rubric exists for the requested round.
        return assignment

    def add(value):
        calls["added"] = value

    def commit():
        calls["committed"] = True

    db = SimpleNamespace(
        get=lambda model, key: judge if key == data.judge_id else team,
        scalar=scalar,
        add=add,
        commit=commit,
    )

    result = create_assignment(db, data)

    assert result is assignment
    assert calls["added"].judge_id == data.judge_id
    assert calls["added"].team_id == data.team_id
    assert calls["added"].round == EvaluationRound.ONLINE
    assert calls["committed"] is True
    assert result.evaluation is None


def test_duplicate_assignment_is_reported_as_conflict():
    data = _payload()
    judge = SimpleNamespace(id=data.judge_id)
    team = SimpleNamespace(id=data.team_id)

    def commit():
        raise IntegrityError("insert", {}, Exception("duplicate"))

    db = SimpleNamespace(
        get=lambda model, key: judge if key == data.judge_id else team,
        scalar=lambda statement: uuid4(),
        add=lambda value: None,
        commit=commit,
        rollback=lambda: None,
    )

    with pytest.raises(HTTPException) as error:
        create_assignment(db, data)

    assert error.value.status_code == 409


def test_get_assignment_returns_404_when_missing():
    db = SimpleNamespace(scalar=lambda statement: None)

    with pytest.raises(HTTPException) as error:
        get_assignment(db, uuid4())

    assert error.value.status_code == 404


def test_list_assignments_applies_filters_and_stable_ordering():
    expected = [SimpleNamespace(id=uuid4())]
    captured = {}

    class ScalarResult:
        def all(self):
            return expected

    def scalars(statement):
        captured["sql"] = str(statement)
        captured["params"] = statement.compile().params
        return ScalarResult()

    round_value = EvaluationRound.OFFLINE
    judge_id = uuid4()
    team_id = uuid4()
    db = SimpleNamespace(scalars=scalars)

    result = list_assignments(
        db,
        round=round_value,
        judge_id=judge_id,
        team_id=team_id,
        limit=25,
        offset=10,
    )

    assert result == expected
    assert "assignments.round" in captured["sql"]
    assert "assignments.judge_id" in captured["sql"]
    assert "assignments.team_id" in captured["sql"]
    assert "ORDER BY assignments.created_at, assignments.id" in captured["sql"]
    assert captured["params"]["param_1"] == 25
    assert captured["params"]["param_2"] == 10
    assert round_value.value in [str(value) for value in captured["params"].values()]
    assert str(judge_id) in [str(value) for value in captured["params"].values()]
    assert str(team_id) in [str(value) for value in captured["params"].values()]
