"""Deterministic development fixtures for the TechFiesta judge portal."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import NAMESPACE_URL, uuid5

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from app.models import (
    Admin,
    Assignment,
    AuditAction,
    AuditActorType,
    Criterion,
    Evaluation,
    EvaluationAudit,
    EvaluationMark,
    EvaluationRound,
    EvaluationStatus,
    Judge,
    ProblemStatement,
    Rubric,
    RubricStatus,
    Team,
)

SEED_NAMESPACE = NAMESPACE_URL
SEED_TIMESTAMP = datetime(2026, 12, 22, 0, 0, tzinfo=UTC)


def seed_id(key: str):
    """Return a stable UUID for a fixture key."""
    return uuid5(SEED_NAMESPACE, f"techfiesta-judge-panel:{key}")


JUDGES = [
    ("judge-001", "Aarav Mehta", "aarav.mehta@example.test"),
    ("judge-002", "Diya Nair", "diya.nair@example.test"),
    ("judge-003", "Kabir Shah", "kabir.shah@example.test"),
    ("judge-004", "Ananya Iyer", "ananya.iyer@example.test"),
]

PROBLEM_STATEMENTS = [
    (
        "ps-001",
        "Accessible Campus",
        "Build technology that improves accessibility across a college campus.",
    ),
    (
        "ps-002",
        "Smart Agriculture",
        "Create a data-driven solution for small and marginal farmers.",
    ),
    (
        "ps-003",
        "Public Health",
        "Develop a privacy-conscious solution for community health access.",
    ),
    (
        "ps-004",
        "Sustainable Mobility",
        "Improve the efficiency and sustainability of local transportation.",
    ),
]

TEAMS = [
    ("team-001", "Byte Builders", "Pune Institute of Technology", "Accessibility", "ps-001"),
    ("team-002", "AgriNova", "Vishwakarma Institute of Technology", "Agriculture", "ps-002"),
    ("team-003", "HealthStack", "MIT World Peace University", "Healthcare", "ps-003"),
    ("team-004", "GreenRoute", "PCCOE", "Sustainability", "ps-004"),
    (
        "team-005",
        "CivicSpark",
        "AISSMS Institute of Information Technology",
        "Civic Tech",
        "ps-001",
    ),
    ("team-006", "FarmSense", "COEP Technological University", "Agriculture", "ps-002"),
]

RUBRICS = [
    ("rubric-online-v1", EvaluationRound.ONLINE, 1),
    ("rubric-offline-v1", EvaluationRound.OFFLINE, 1),
]

CRITERIA = [
    # key, rubric key, name, description, max marks, order
    (
        "online-innovation",
        "rubric-online-v1",
        "Innovation",
        "Originality and novelty of the proposed solution.",
        25,
        0,
    ),
    (
        "online-feasibility",
        "rubric-online-v1",
        "Feasibility",
        "Technical and practical feasibility.",
        25,
        1,
    ),
    (
        "online-impact",
        "rubric-online-v1",
        "Impact",
        "Potential value to the intended users.",
        25,
        2,
    ),
    (
        "online-presentation",
        "rubric-online-v1",
        "Presentation",
        "Clarity and completeness of the submission.",
        25,
        3,
    ),
    (
        "offline-innovation",
        "rubric-offline-v1",
        "Innovation",
        "Originality and differentiation of the final solution.",
        20,
        0,
    ),
    (
        "offline-implementation",
        "rubric-offline-v1",
        "Implementation",
        "Quality, reliability, and completeness of implementation.",
        25,
        1,
    ),
    (
        "offline-impact",
        "rubric-offline-v1",
        "Impact",
        "Evidence of meaningful user or community impact.",
        20,
        2,
    ),
    (
        "offline-scalability",
        "rubric-offline-v1",
        "Scalability",
        "Potential to scale and sustain the solution.",
        15,
        3,
    ),
    (
        "offline-presentation",
        "rubric-offline-v1",
        "Presentation and Q&A",
        "Communication, demonstration, and responses.",
        20,
        4,
    ),
]

ASSIGNMENTS = [
    # external id, team key, judge key, round
    ("assignment-001", "team-001", "judge-001", EvaluationRound.ONLINE),
    ("assignment-002", "team-002", "judge-001", EvaluationRound.ONLINE),
    ("assignment-003", "team-003", "judge-002", EvaluationRound.ONLINE),
    ("assignment-004", "team-004", "judge-002", EvaluationRound.ONLINE),
    ("assignment-005", "team-001", "judge-003", EvaluationRound.OFFLINE),
    ("assignment-006", "team-002", "judge-004", EvaluationRound.OFFLINE),
    ("assignment-007", "team-003", "judge-003", EvaluationRound.OFFLINE),
    ("assignment-008", "team-004", "judge-004", EvaluationRound.OFFLINE),
]

# A missing evaluation intentionally represents an assignment not yet started.
EVALUATIONS = [
    # assignment key, status, marks keyed by criterion key, comments
    (
        "assignment-001",
        EvaluationStatus.SUBMITTED,
        {
            "online-innovation": 22,
            "online-feasibility": 20,
            "online-impact": 23,
            "online-presentation": 21,
        },
        "Strong problem framing and a convincing prototype.",
    ),
    (
        "assignment-002",
        EvaluationStatus.DRAFT,
        {"online-innovation": 19, "online-feasibility": 18},
        "Review implementation details before submitting.",
    ),
    (
        "assignment-004",
        EvaluationStatus.REOPENED,
        {
            "online-innovation": 20,
            "online-feasibility": 21,
            "online-impact": 18,
            "online-presentation": 19,
        },
        "Reopened for a clarification to the impact assessment.",
    ),
    (
        "assignment-005",
        EvaluationStatus.SUBMITTED,
        {
            "offline-innovation": 18,
            "offline-implementation": 22,
            "offline-impact": 17,
            "offline-scalability": 12,
            "offline-presentation": 18,
        },
        "Well-executed offline demonstration.",
    ),
    (
        "assignment-006",
        EvaluationStatus.DRAFT,
        {"offline-innovation": 16, "offline-implementation": 20, "offline-impact": 15},
        "Offline review is in progress.",
    ),
]


def _merge(session: Session, model, **values) -> None:
    session.merge(model(**values))


def seed_database(
    session: Session,
    *,
    admin_name: str,
    admin_email: str,
    admin_password: str,
    judge_password: str | None = None,
) -> dict[str, int]:
    """Insert or update deterministic domain fixtures and one development admin."""
    normalized_email = admin_email.strip().lower()
    if not normalized_email or not admin_password:
        raise ValueError("A non-empty admin email and password are required")
    admin_id = seed_id(f"admin:{normalized_email}")
    password_hasher = PasswordHasher()
    existing_admin = session.get(Admin, admin_id)
    if existing_admin is None:
        admin_hash = password_hasher.hash(admin_password)
    else:
        try:
            password_hasher.verify(existing_admin.password_hash, admin_password)
            admin_hash = existing_admin.password_hash
        except VerifyMismatchError:
            admin_hash = password_hasher.hash(admin_password)
    _merge(
        session,
        Admin,
        id=admin_id,
        name=admin_name.strip(),
        email=normalized_email,
        password_hash=admin_hash,
    )

    judge_ids = {key: seed_id(key) for key, *_ in JUDGES}
    problem_ids = {key: seed_id(key) for key, *_ in PROBLEM_STATEMENTS}
    team_ids = {key: seed_id(key) for key, *_ in TEAMS}
    rubric_ids = {key: seed_id(key) for key, *_ in RUBRICS}
    criterion_ids = {key: seed_id(key) for key, *_ in CRITERIA}
    assignment_ids = {key: seed_id(key) for key, *_ in ASSIGNMENTS}

    for external_id, name, email in JUDGES:
        judge_values = {
            "id": judge_ids[external_id],
            "external_id": external_id,
            "name": name,
            "email": email,
        }
        if judge_password:
            existing_judge = session.get(Judge, judge_ids[external_id])
            if existing_judge is not None and existing_judge.password_hash:
                try:
                    password_hasher.verify(existing_judge.password_hash, judge_password)
                    judge_values["password_hash"] = existing_judge.password_hash
                except VerifyMismatchError:
                    judge_values["password_hash"] = password_hasher.hash(judge_password)
            else:
                judge_values["password_hash"] = password_hasher.hash(judge_password)
        _merge(
            session,
            Judge,
            **judge_values,
        )

    for external_id, title, description in PROBLEM_STATEMENTS:
        _merge(
            session,
            ProblemStatement,
            id=problem_ids[external_id],
            external_id=external_id,
            title=title,
            description=description,
        )

    for external_id, name, college, domain, problem_key in TEAMS:
        _merge(
            session,
            Team,
            id=team_ids[external_id],
            external_id=external_id,
            name=name,
            college=college,
            domain=domain,
            problem_statement_id=problem_ids[problem_key],
            submission_url=f"https://example.test/submissions/{external_id}",
            presentation_url=f"https://example.test/presentations/{external_id}",
        )

    for key, round_name, version in RUBRICS:
        _merge(
            session,
            Rubric,
            id=rubric_ids[key],
            round=round_name,
            version=version,
            status=RubricStatus.FROZEN,
            effective_at=SEED_TIMESTAMP,
            frozen_at=SEED_TIMESTAMP,
        )

    for key, rubric_key, name, description, maximum, order in CRITERIA:
        _merge(
            session,
            Criterion,
            id=criterion_ids[key],
            rubric_id=rubric_ids[rubric_key],
            name=name,
            description=description,
            max_marks=Decimal(str(maximum)),
            order_index=order,
            is_active=True,
        )

    assignment_rounds = {}
    for external_id, team_key, judge_key, round_name in ASSIGNMENTS:
        assignment_rounds[external_id] = round_name
        _merge(
            session,
            Assignment,
            id=assignment_ids[external_id],
            external_id=external_id,
            team_id=team_ids[team_key],
            judge_id=judge_ids[judge_key],
            round=round_name,
        )

    rubric_for_round = {
        EvaluationRound.ONLINE: "rubric-online-v1",
        EvaluationRound.OFFLINE: "rubric-offline-v1",
    }
    criterion_maxima = {key: Decimal(str(maximum)) for key, _, _, _, maximum, _ in CRITERIA}
    evaluation_count = 0
    mark_count = 0
    audit_count = 0

    for assignment_key, status, marks, comments in EVALUATIONS:
        evaluation_id = seed_id(f"evaluation:{assignment_key}")
        rubric_key = rubric_for_round[assignment_rounds[assignment_key]]
        max_total = sum(
            (maximum for key, rubric, _, _, maximum, _ in CRITERIA if rubric == rubric_key),
            Decimal("0"),
        )
        total_score = sum((Decimal(str(value)) for value in marks.values()), Decimal("0"))
        submitted_at = SEED_TIMESTAMP if status == EvaluationStatus.SUBMITTED else None

        _merge(
            session,
            Evaluation,
            id=evaluation_id,
            assignment_id=assignment_ids[assignment_key],
            rubric_id=rubric_ids[rubric_key],
            status=status,
            total_score=total_score,
            max_total=max_total,
            comments=comments,
            submitted_at=submitted_at,
        )
        evaluation_count += 1

        for criterion_key, value in marks.items():
            if Decimal(str(value)) > criterion_maxima[criterion_key]:
                raise ValueError(f"Seed mark exceeds maximum for {criterion_key}")
            _merge(
                session,
                EvaluationMark,
                id=seed_id(f"mark:{assignment_key}:{criterion_key}"),
                evaluation_id=evaluation_id,
                criterion_id=criterion_ids[criterion_key],
                marks=Decimal(str(value)),
            )
            mark_count += 1

        action = {
            EvaluationStatus.DRAFT: AuditAction.DRAFT_SAVED,
            EvaluationStatus.SUBMITTED: AuditAction.SUBMITTED,
            EvaluationStatus.REOPENED: AuditAction.REOPENED,
        }[status]
        _merge(
            session,
            EvaluationAudit,
            id=seed_id(f"audit:{assignment_key}:{action.value}"),
            evaluation_id=evaluation_id,
            actor_id=None,
            actor_type=AuditActorType.SYSTEM,
            action=action,
            reason="Created by the development seed dataset.",
            old_values=None,
            new_values={"status": status.value, "total_score": str(total_score)},
            created_at=SEED_TIMESTAMP,
        )
        audit_count += 1

    session.flush()
    return {
        "admins": 1,
        "judges": len(JUDGES),
        "problem_statements": len(PROBLEM_STATEMENTS),
        "teams": len(TEAMS),
        "rubrics": len(RUBRICS),
        "criteria": len(CRITERIA),
        "assignments": len(ASSIGNMENTS),
        "evaluations": evaluation_count,
        "marks": mark_count,
        "audit_events": audit_count,
    }
