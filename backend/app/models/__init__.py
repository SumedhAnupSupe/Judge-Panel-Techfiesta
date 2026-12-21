"""SQLAlchemy domain models.

Importing this module registers every model with Base.metadata for Alembic.
"""

from app.models.domain import (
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
from app.models.enums import (
    AuditAction,
    AuditActorType,
    EvaluationRound,
    EvaluationStatus,
    RubricStatus,
)

__all__ = [
    "Admin",
    "Assignment",
    "AuditAction",
    "AuditActorType",
    "Criterion",
    "Evaluation",
    "EvaluationAudit",
    "EvaluationMark",
    "EvaluationRound",
    "EvaluationStatus",
    "Judge",
    "ProblemStatement",
    "Rubric",
    "RubricStatus",
    "Team",
]
