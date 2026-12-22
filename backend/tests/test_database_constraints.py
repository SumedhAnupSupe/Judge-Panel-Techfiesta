from uuid import uuid4

import pytest
from sqlalchemy import insert
from sqlalchemy.exc import IntegrityError

from app.database.session import engine
from app.models import (
    Assignment,
    Criterion,
    Evaluation,
    EvaluationMark,
    EvaluationRound,
    Judge,
    Rubric,
    Team,
)


@pytest.fixture
def db_connection():
    """Use a transaction so each constraint test leaves the database unchanged."""
    with engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


def _assert_rejected(connection, statement) -> None:
    with pytest.raises(IntegrityError):
        with connection.begin_nested():
            connection.execute(statement)


def _insert_judge_and_team(connection):
    judge_id = uuid4()
    team_id = uuid4()
    connection.execute(
        insert(Judge).values(
            id=judge_id,
            external_id=f"judge-{judge_id}",
            name="Constraint Test Judge",
        )
    )
    connection.execute(
        insert(Team).values(
            id=team_id,
            external_id=f"team-{team_id}",
            name="Constraint Test Team",
            college="Test College",
            domain="Test Domain",
        )
    )
    return judge_id, team_id


def test_postgres_rejects_assignment_with_unknown_foreign_keys(db_connection) -> None:
    _assert_rejected(
        db_connection,
        insert(Assignment).values(
            id=uuid4(),
            team_id=uuid4(),
            judge_id=uuid4(),
            round=EvaluationRound.ONLINE,
        ),
    )


def test_postgres_rejects_duplicate_team_judge_round_assignment(db_connection) -> None:
    judge_id, team_id = _insert_judge_and_team(db_connection)
    values = {
        "team_id": team_id,
        "judge_id": judge_id,
        "round": EvaluationRound.ONLINE,
    }
    db_connection.execute(insert(Assignment).values(id=uuid4(), **values))

    _assert_rejected(
        db_connection,
        insert(Assignment).values(id=uuid4(), **values),
    )


def test_postgres_rejects_duplicate_evaluation_marks(db_connection) -> None:
    judge_id, team_id = _insert_judge_and_team(db_connection)
    rubric_id = uuid4()
    criterion_id = uuid4()
    assignment_id = uuid4()
    evaluation_id = uuid4()

    db_connection.execute(
        insert(Rubric).values(
            id=rubric_id,
            round=EvaluationRound.ONLINE,
            version=1,
        )
    )
    db_connection.execute(
        insert(Criterion).values(
            id=criterion_id,
            rubric_id=rubric_id,
            name="Novelty",
            max_marks=20,
            order_index=0,
        )
    )
    db_connection.execute(
        insert(Assignment).values(
            id=assignment_id,
            team_id=team_id,
            judge_id=judge_id,
            round=EvaluationRound.ONLINE,
        )
    )
    db_connection.execute(
        insert(Evaluation).values(
            id=evaluation_id,
            assignment_id=assignment_id,
            rubric_id=rubric_id,
            max_total=20,
        )
    )
    mark = {
        "evaluation_id": evaluation_id,
        "criterion_id": criterion_id,
        "marks": 18,
    }
    db_connection.execute(insert(EvaluationMark).values(id=uuid4(), **mark))

    _assert_rejected(
        db_connection,
        insert(EvaluationMark).values(id=uuid4(), **mark),
    )


def test_postgres_rejects_negative_marks(db_connection) -> None:
    judge_id, team_id = _insert_judge_and_team(db_connection)
    rubric_id = uuid4()
    criterion_id = uuid4()
    assignment_id = uuid4()
    evaluation_id = uuid4()

    db_connection.execute(
        insert(Rubric).values(
            id=rubric_id,
            round=EvaluationRound.ONLINE,
            version=1,
        )
    )
    db_connection.execute(
        insert(Criterion).values(
            id=criterion_id,
            rubric_id=rubric_id,
            name="Novelty",
            max_marks=20,
            order_index=0,
        )
    )
    db_connection.execute(
        insert(Assignment).values(
            id=assignment_id,
            team_id=team_id,
            judge_id=judge_id,
            round=EvaluationRound.ONLINE,
        )
    )
    db_connection.execute(
        insert(Evaluation).values(
            id=evaluation_id,
            assignment_id=assignment_id,
            rubric_id=rubric_id,
            max_total=20,
        )
    )

    _assert_rejected(
        db_connection,
        insert(EvaluationMark).values(
            id=uuid4(),
            evaluation_id=evaluation_id,
            criterion_id=criterion_id,
            marks=-1,
        ),
    )


def test_postgres_rejects_duplicate_rubric_versions_per_round(db_connection) -> None:
    values = {"round": EvaluationRound.OFFLINE, "version": 1}
    db_connection.execute(insert(Rubric).values(id=uuid4(), **values))

    _assert_rejected(
        db_connection,
        insert(Rubric).values(id=uuid4(), **values),
    )
