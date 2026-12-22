"""Add the active rubric lifecycle state.

Revision ID: 0006_rubric_active_state
Revises: 0005_offline_round
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006_rubric_active_state"
down_revision: str | None = "0005_offline_round"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Active is an intermediate, editable state before the rubric is frozen.
    op.execute("ALTER TYPE rubric_status ADD VALUE IF NOT EXISTS 'active' BEFORE 'frozen'")


def downgrade() -> None:
    # PostgreSQL cannot remove an enum value directly. Convert any active rows
    # back to draft, then recreate the enum without active.
    op.execute("UPDATE rubrics SET status = 'draft' WHERE status = 'active'")
    op.execute("ALTER TABLE rubrics ALTER COLUMN status DROP DEFAULT")
    op.execute("ALTER TYPE rubric_status RENAME TO rubric_status_old")
    op.execute("CREATE TYPE rubric_status AS ENUM ('draft', 'frozen')")
    op.execute(
        "ALTER TABLE rubrics ALTER COLUMN status TYPE rubric_status "
        "USING status::text::rubric_status"
    )
    op.execute("ALTER TABLE rubrics ALTER COLUMN status SET DEFAULT 'draft'")
    op.execute("DROP TYPE rubric_status_old")
