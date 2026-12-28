"""Add password hashes for demo judge authentication.

Revision ID: 0004_judge_password_hash
Revises: 0003_admins
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_judge_password_hash"
down_revision: str | None = "0003_admins"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("judges", sa.Column("password_hash", sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column("judges", "password_hash")
