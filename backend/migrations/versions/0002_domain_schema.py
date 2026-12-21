"""Create the PS03 domain schema.

Revision ID: 0002_domain_schema
Revises: 0001_initial
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_domain_schema"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


evaluation_round = postgresql.ENUM(
    "online", "finale", name="evaluation_round", create_type=False
)
rubric_status = postgresql.ENUM(
    "draft", "frozen", name="rubric_status", create_type=False
)
evaluation_status = postgresql.ENUM(
    "draft", "submitted", "reopened", name="evaluation_status", create_type=False
)
audit_actor_type = postgresql.ENUM(
    "admin", "judge", "system", name="audit_actor_type", create_type=False
)
audit_action = postgresql.ENUM(
    "draft_saved",
    "submitted",
    "reopened",
    "resubmitted",
    "marks_updated",
    name="audit_action",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    for enum_type in (
        evaluation_round,
        rubric_status,
        evaluation_status,
        audit_actor_type,
        audit_action,
    ):
        enum_type.create(bind, checkfirst=True)

    op.create_table(
        "judges",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("external_id"),
    )

    op.create_table(
        "problem_statements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=120), nullable=True),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
    )

    op.create_table(
        "rubrics",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("round", evaluation_round, nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", rubric_status, server_default="draft", nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("version > 0", name="ck_rubrics_version_positive"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("round", "version", name="uq_rubrics_round_version"),
    )
    op.create_index("ix_rubrics_round_status", "rubrics", ["round", "status"])

    op.create_table(
        "teams",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("college", sa.String(length=200), nullable=False),
        sa.Column("domain", sa.String(length=120), nullable=False),
        sa.Column("problem_statement_id", sa.Uuid(), nullable=True),
        sa.Column("submission_url", sa.String(length=2048), nullable=True),
        sa.Column("presentation_url", sa.String(length=2048), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["problem_statement_id"],
            ["problem_statements.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
    )

    op.create_table(
        "criteria",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("rubric_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("max_marks", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("max_marks > 0", name="ck_criteria_max_marks_positive"),
        sa.CheckConstraint("order_index >= 0", name="ck_criteria_order_nonnegative"),
        sa.ForeignKeyConstraint(["rubric_id"], ["rubrics.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_criteria_rubric_order", "criteria", ["rubric_id", "order_index"])

    op.create_table(
        "assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=120), nullable=True),
        sa.Column("team_id", sa.Uuid(), nullable=False),
        sa.Column("judge_id", sa.Uuid(), nullable=False),
        sa.Column("round", evaluation_round, nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["judge_id"], ["judges.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["team_id"], ["teams.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
        sa.UniqueConstraint("team_id", "judge_id", "round", name="uq_assignments_team_judge_round"),
    )
    op.create_index("ix_assignments_judge_round", "assignments", ["judge_id", "round"])
    op.create_index("ix_assignments_team_round", "assignments", ["team_id", "round"])

    op.create_table(
        "evaluations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("assignment_id", sa.Uuid(), nullable=False),
        sa.Column("rubric_id", sa.Uuid(), nullable=False),
        sa.Column("status", evaluation_status, server_default="draft", nullable=False),
        sa.Column(
            "total_score", sa.Numeric(precision=10, scale=2), server_default="0", nullable=False
        ),
        sa.Column("max_total", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("comments", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("max_total > 0", name="ck_evaluations_max_total_positive"),
        sa.CheckConstraint("total_score >= 0", name="ck_evaluations_total_nonnegative"),
        sa.ForeignKeyConstraint(["assignment_id"], ["assignments.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["rubric_id"], ["rubrics.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assignment_id", name="uq_evaluations_assignment"),
    )
    op.create_index("ix_evaluations_status", "evaluations", ["status"])

    op.create_table(
        "evaluation_marks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("evaluation_id", sa.Uuid(), nullable=False),
        sa.Column("criterion_id", sa.Uuid(), nullable=False),
        sa.Column("marks", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("marks >= 0", name="ck_evaluation_marks_nonnegative"),
        sa.ForeignKeyConstraint(["criterion_id"], ["criteria.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["evaluation_id"], ["evaluations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("evaluation_id", "criterion_id", name="uq_marks_evaluation_criterion"),
    )
    op.create_index("ix_evaluation_marks_criterion", "evaluation_marks", ["criterion_id"])

    op.create_table(
        "evaluation_audit",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("evaluation_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("actor_type", audit_actor_type, nullable=False),
        sa.Column("action", audit_action, nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("old_values", sa.JSON(), nullable=True),
        sa.Column("new_values", sa.JSON(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["evaluation_id"], ["evaluations.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_evaluation_audit_evaluation_created",
        "evaluation_audit",
        ["evaluation_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_evaluation_audit_evaluation_created", table_name="evaluation_audit")
    op.drop_table("evaluation_audit")
    op.drop_index("ix_evaluation_marks_criterion", table_name="evaluation_marks")
    op.drop_table("evaluation_marks")
    op.drop_index("ix_evaluations_status", table_name="evaluations")
    op.drop_table("evaluations")
    op.drop_index("ix_assignments_team_round", table_name="assignments")
    op.drop_index("ix_assignments_judge_round", table_name="assignments")
    op.drop_table("assignments")
    op.drop_index("ix_criteria_rubric_order", table_name="criteria")
    op.drop_table("criteria")
    op.drop_table("teams")
    op.drop_index("ix_rubrics_round_status", table_name="rubrics")
    op.drop_table("rubrics")
    op.drop_table("problem_statements")
    op.drop_table("judges")

    bind = op.get_bind()
    for enum_type in (
        audit_action,
        audit_actor_type,
        evaluation_status,
        rubric_status,
        evaluation_round,
    ):
        enum_type.drop(bind, checkfirst=True)
