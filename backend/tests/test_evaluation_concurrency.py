from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import delete

from app.database.session import SessionLocal
from app.models import (
    Assignment,
    Criterion,
    Evaluation,
    EvaluationAudit,
    EvaluationMark,
    Judge,
    Rubric,
    Team,
)
from app.models.enums import EvaluationRound, EvaluationStatus, RubricStatus
from app.services.evaluations import submit_evaluation


def test_concurrent_submits_have_one_winner_on_postgresql() -> None:
    judge_id, team_id, rubric_id = uuid4(), uuid4(), uuid4()
    criterion_id, assignment_id, evaluation_id = uuid4(), uuid4(), uuid4()
    with SessionLocal.begin() as session:
        session.add_all(
            [
                Judge(id=judge_id, external_id=f"concurrency-judge-{judge_id}", name="Judge"),
                Team(
                    id=team_id,
                    external_id=f"concurrency-team-{team_id}",
                    name="Team",
                    college="College",
                    domain="Domain",
                ),
                Rubric(
                    id=rubric_id,
                    round=EvaluationRound.ONLINE,
                    version=1,
                    status=RubricStatus.FROZEN,
                ),
                Criterion(
                    id=criterion_id,
                    rubric_id=rubric_id,
                    name="Criterion",
                    description="Criterion",
                    max_marks=Decimal("10.00"),
                    order_index=0,
                ),
                Assignment(
                    id=assignment_id,
                    team_id=team_id,
                    judge_id=judge_id,
                    round=EvaluationRound.ONLINE,
                ),
                Evaluation(
                    id=evaluation_id,
                    assignment_id=assignment_id,
                    rubric_id=rubric_id,
                    status=EvaluationStatus.DRAFT,
                    total_score=Decimal("10.00"),
                    max_total=Decimal("10.00"),
                ),
                EvaluationMark(
                    evaluation_id=evaluation_id,
                    criterion_id=criterion_id,
                    marks=Decimal("10.00"),
                ),
            ]
        )

    barrier = Barrier(2)

    def submit() -> str:
        with SessionLocal() as session:
            barrier.wait()
            try:
                submit_evaluation(session, evaluation_id, actor_id=judge_id)
                return "submitted"
            except HTTPException as error:
                session.rollback()
                return f"error:{error.status_code}"

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: submit(), range(2)))
        assert results.count("submitted") == 1
        assert results.count("error:409") == 1
    finally:
        with SessionLocal.begin() as session:
            session.execute(
                delete(EvaluationAudit).where(EvaluationAudit.evaluation_id == evaluation_id)
            )
            session.execute(
                delete(EvaluationMark).where(EvaluationMark.evaluation_id == evaluation_id)
            )
            session.execute(delete(Evaluation).where(Evaluation.id == evaluation_id))
            session.execute(delete(Assignment).where(Assignment.id == assignment_id))
            session.execute(delete(Criterion).where(Criterion.id == criterion_id))
            session.execute(delete(Rubric).where(Rubric.id == rubric_id))
            session.execute(delete(Team).where(Team.id == team_id))
            session.execute(delete(Judge).where(Judge.id == judge_id))
