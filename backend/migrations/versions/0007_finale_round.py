"""Restore the finale evaluation round name from the PS03 specification.

Revision ID: 0007_finale_round
Revises: 0006_rubric_active_state
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0007_finale_round"
down_revision: str | None = "0006_rubric_active_state"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Rename in place so existing finale-round assignments and rubrics retain
    # their relationships and data.
    op.execute("ALTER TYPE evaluation_round RENAME VALUE 'offline' TO 'finale'")


def downgrade() -> None:
    op.execute("ALTER TYPE evaluation_round RENAME VALUE 'finale' TO 'offline'")
