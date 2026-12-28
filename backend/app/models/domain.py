from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.enums import (
    AuditAction,
    AuditActorType,
    EvaluationRound,
    EvaluationStatus,
    RubricStatus,
)


def _enum_values(enum_class: type) -> list[str]:
    return [member.value for member in enum_class]


# Reuse the same Enum objects wherever a domain enum appears in more than one
# table. This gives PostgreSQL one named enum type instead of duplicate types.
ROUND_DB_ENUM = Enum(
    EvaluationRound,
    name="evaluation_round",
    values_callable=_enum_values,
    validate_strings=True,
)
RUBRIC_STATUS_DB_ENUM = Enum(
    RubricStatus,
    name="rubric_status",
    values_callable=_enum_values,
    validate_strings=True,
)
EVALUATION_STATUS_DB_ENUM = Enum(
    EvaluationStatus,
    name="evaluation_status",
    values_callable=_enum_values,
    validate_strings=True,
)
AUDIT_ACTOR_TYPE_DB_ENUM = Enum(
    AuditActorType,
    name="audit_actor_type",
    values_callable=_enum_values,
    validate_strings=True,
)
AUDIT_ACTION_DB_ENUM = Enum(
    AuditAction,
    name="audit_action",
    values_callable=_enum_values,
    validate_strings=True,
)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class Admin(TimestampMixin, Base):
    __tablename__ = "admins"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)


class Judge(TimestampMixin, Base):
    __tablename__ = "judges"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255))

    assignments: Mapped[list[Assignment]] = relationship(back_populates="judge")


class ProblemStatement(TimestampMixin, Base):
    __tablename__ = "problem_statements"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    teams: Mapped[list[Team]] = relationship(back_populates="problem_statement")


class Team(TimestampMixin, Base):
    __tablename__ = "teams"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    college: Mapped[str] = mapped_column(String(200), nullable=False)
    domain: Mapped[str] = mapped_column(String(120), nullable=False)
    problem_statement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("problem_statements.id", ondelete="RESTRICT"),
    )
    submission_url: Mapped[str | None] = mapped_column(String(2048))
    presentation_url: Mapped[str | None] = mapped_column(String(2048))

    problem_statement: Mapped[ProblemStatement | None] = relationship(back_populates="teams")
    assignments: Mapped[list[Assignment]] = relationship(back_populates="team")


class Rubric(TimestampMixin, Base):
    __tablename__ = "rubrics"
    __table_args__ = (
        UniqueConstraint("round", "version", name="uq_rubrics_round_version"),
        CheckConstraint("version > 0", name="ck_rubrics_version_positive"),
        Index("ix_rubrics_round_status", "round", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    round: Mapped[EvaluationRound] = mapped_column(ROUND_DB_ENUM, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[RubricStatus] = mapped_column(
        RUBRIC_STATUS_DB_ENUM,
        nullable=False,
        default=RubricStatus.DRAFT,
        server_default=RubricStatus.DRAFT.value,
    )
    effective_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    frozen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    criteria: Mapped[list[Criterion]] = relationship(
        back_populates="rubric",
        order_by="Criterion.order_index",
    )
    evaluations: Mapped[list[Evaluation]] = relationship(back_populates="rubric")


class Criterion(TimestampMixin, Base):
    __tablename__ = "criteria"
    __table_args__ = (
        CheckConstraint("max_marks > 0", name="ck_criteria_max_marks_positive"),
        CheckConstraint("order_index >= 0", name="ck_criteria_order_nonnegative"),
        Index("ix_criteria_rubric_order", "rubric_id", "order_index"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rubric_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("rubrics.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    max_marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default="true"
    )

    rubric: Mapped[Rubric] = relationship(back_populates="criteria")
    evaluation_marks: Mapped[list[EvaluationMark]] = relationship(back_populates="criterion")


class Assignment(TimestampMixin, Base):
    __tablename__ = "assignments"
    __table_args__ = (
        UniqueConstraint("team_id", "judge_id", "round", name="uq_assignments_team_judge_round"),
        Index("ix_assignments_judge_round", "judge_id", "round"),
        Index("ix_assignments_team_round", "team_id", "round"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    team_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("teams.id", ondelete="RESTRICT"), nullable=False
    )
    judge_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("judges.id", ondelete="RESTRICT"), nullable=False
    )
    round: Mapped[EvaluationRound] = mapped_column(ROUND_DB_ENUM, nullable=False)

    team: Mapped[Team] = relationship(back_populates="assignments")
    judge: Mapped[Judge] = relationship(back_populates="assignments")
    evaluation: Mapped[Evaluation | None] = relationship(
        back_populates="assignment",
        uselist=False,
    )


class Evaluation(TimestampMixin, Base):
    __tablename__ = "evaluations"
    __table_args__ = (
        UniqueConstraint("assignment_id", name="uq_evaluations_assignment"),
        CheckConstraint("total_score >= 0", name="ck_evaluations_total_nonnegative"),
        CheckConstraint("max_total > 0", name="ck_evaluations_max_total_positive"),
        Index("ix_evaluations_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("assignments.id", ondelete="RESTRICT"), nullable=False
    )
    rubric_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("rubrics.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[EvaluationStatus] = mapped_column(
        EVALUATION_STATUS_DB_ENUM,
        nullable=False,
        default=EvaluationStatus.DRAFT,
        server_default=EvaluationStatus.DRAFT.value,
    )
    total_score: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False, default=Decimal("0"), server_default="0"
    )
    max_total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    comments: Mapped[str | None] = mapped_column(Text)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    assignment: Mapped[Assignment] = relationship(back_populates="evaluation")
    rubric: Mapped[Rubric] = relationship(back_populates="evaluations")
    marks: Mapped[list[EvaluationMark]] = relationship(back_populates="evaluation")
    audit_events: Mapped[list[EvaluationAudit]] = relationship(
        back_populates="evaluation",
        order_by="EvaluationAudit.created_at",
    )


class EvaluationMark(TimestampMixin, Base):
    __tablename__ = "evaluation_marks"
    __table_args__ = (
        UniqueConstraint("evaluation_id", "criterion_id", name="uq_marks_evaluation_criterion"),
        CheckConstraint("marks >= 0", name="ck_evaluation_marks_nonnegative"),
        Index("ix_evaluation_marks_criterion", "criterion_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evaluations.id", ondelete="RESTRICT"), nullable=False
    )
    criterion_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("criteria.id", ondelete="RESTRICT"), nullable=False
    )
    marks: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)

    evaluation: Mapped[Evaluation] = relationship(back_populates="marks")
    criterion: Mapped[Criterion] = relationship(back_populates="evaluation_marks")


class EvaluationAudit(Base):
    __tablename__ = "evaluation_audit"
    __table_args__ = (
        Index("ix_evaluation_audit_evaluation_created", "evaluation_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("evaluations.id", ondelete="RESTRICT"), nullable=False
    )
    # actor_id is the authenticated principal UUID. It intentionally has no FK
    # until the authentication/user-account model is introduced.
    actor_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True))
    actor_type: Mapped[AuditActorType] = mapped_column(
        AUDIT_ACTOR_TYPE_DB_ENUM,
        nullable=False,
    )
    action: Mapped[AuditAction] = mapped_column(AUDIT_ACTION_DB_ENUM, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    old_values: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    new_values: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    evaluation: Mapped[Evaluation] = relationship(back_populates="audit_events")
