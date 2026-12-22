"""Rename the finale evaluation round to offline.

Revision ID: 0005_offline_round
Revises: 0004_judge_password_hash
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005_offline_round"
down_revision: str | None = "0004_judge_password_hash"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # PostgreSQL enum rename preserves existing rubric and assignment rows.
    op.execute("ALTER TYPE evaluation_round RENAME VALUE 'finale' TO 'offline'")


def downgrade() -> None:
    op.execute("ALTER TYPE evaluation_round RENAME VALUE 'offline' TO 'finale'")
