from sqlalchemy import func, select

from app.database.session import SessionLocal
from app.models import (
    Admin,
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
from argon2 import PasswordHasher

from app.seed.fixtures import seed_database


def _count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_seed_is_repeatable_and_does_not_duplicate_rows() -> None:
    with SessionLocal() as session:
        try:
            seed_args = {
                "admin_name": "Demo Administrator",
                "admin_email": "admin@example.test",
                "admin_password": "test-only-password",
            }
            first_counts = seed_database(session, **seed_args)
            second_counts = seed_database(session, **seed_args)

            assert first_counts == second_counts
            admin = session.scalar(select(Admin).where(Admin.email == "admin@example.test"))
            assert admin is not None
            assert admin.password_hash != "test-only-password"
            assert PasswordHasher().verify(admin.password_hash, "test-only-password")
            assert _count(session, Admin) == 1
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
