from sqlalchemy import func, select

from app.database.session import SessionLocal
from app.models import (
    Assignment,
    Criterion,
    Evaluation,
    EvaluationAudit,
    EvaluationMark,
    Judge,
    ProblemStatement,
    Rubric,
    Team,
)
from app.seed.fixtures import seed_database


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_seed_is_repeatable_and_does_not_duplicate_rows() -> None:
    with SessionLocal() as session:
        try:
            first_counts = seed_database(session)
            second_counts = seed_database(session)

            assert first_counts == second_counts
            assert _count(session, Judge) == 4
            assert _count(session, ProblemStatement) == 4
            assert _count(session, Team) == 6
            assert _count(session, Rubric) == 2
            assert _count(session, Criterion) == 9
            assert _count(session, Assignment) == 8
            assert _count(session, Evaluation) == 5
            assert _count(session, EvaluationMark) == 18
            assert _count(session, EvaluationAudit) == 5
        finally:
            # Keep the shared CI database clean after this integration test.
            session.rollback()
