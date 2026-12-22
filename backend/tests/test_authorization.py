from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from app.core.dependencies import (
    Principal,
    get_authorized_assignment,
    get_authorized_evaluation,
    get_current_principal,
    require_admin,
    require_judge,
)


def principal(role: str, user_id=None) -> Principal:
    return Principal(
        id=user_id or uuid4(),
        name="Test User",
        email="test@example.com",
        role=role,
    )


def test_missing_cookie_rejects_unauthenticated_request() -> None:
    request = Request({"type": "http", "headers": [], "method": "GET", "path": "/"})

    with pytest.raises(HTTPException) as error:
        get_current_principal(request, db=SimpleNamespace())

    assert error.value.status_code == 401


def test_admin_and_judge_role_guards() -> None:
    admin = principal("admin")
    judge = principal("judge")

    assert require_admin(admin) == admin
    assert require_judge(judge) == judge

    with pytest.raises(HTTPException) as error:
        require_admin(judge)
    assert error.value.status_code == 403

    with pytest.raises(HTTPException) as error:
        require_judge(admin)
    assert error.value.status_code == 403


def test_judge_cannot_access_another_judges_assignment() -> None:
    judge = principal("judge")
    assignment = SimpleNamespace(id=uuid4(), judge_id=uuid4())
    db = SimpleNamespace(get=lambda model, record_id: assignment)

    with pytest.raises(HTTPException) as error:
        get_authorized_assignment(assignment.id, judge, db)

    assert error.value.status_code == 404


def test_judge_can_access_own_assignment_and_admin_can_access_any_assignment() -> None:
    judge = principal("judge")
    assignment = SimpleNamespace(id=uuid4(), judge_id=judge.id)
    db = SimpleNamespace(get=lambda model, record_id: assignment)

    assert get_authorized_assignment(assignment.id, judge, db) is assignment
    assert get_authorized_assignment(assignment.id, principal("admin"), db) is assignment


def test_judge_evaluation_lookup_is_scoped_to_owned_assignments() -> None:
    judge = principal("judge")
    evaluation_id = uuid4()
    captured = {}

    def scalar(statement):
        captured["sql"] = str(statement)
        captured["params"] = statement.compile().params
        return None

    db = SimpleNamespace(scalar=scalar)

    with pytest.raises(HTTPException) as error:
        get_authorized_evaluation(evaluation_id, judge, db)

    assert error.value.status_code == 404
    assert "assignments.judge_id" in captured["sql"]
    assert judge.id in captured["params"].values()


def test_admin_evaluation_lookup_is_not_limited_by_judge_id() -> None:
    admin = principal("admin")
    evaluation = SimpleNamespace(id=uuid4())
    captured = {}

    def scalar(statement):
        captured["sql"] = str(statement)
        return evaluation

    db = SimpleNamespace(scalar=scalar)

    assert get_authorized_evaluation(evaluation.id, admin, db) is evaluation
    assert "assignments.judge_id" not in captured["sql"]
