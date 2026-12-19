"""Initial migration baseline.

This empty revision establishes Alembic history for the scaffold. Add actual
schema migrations as SQLAlchemy models are introduced.
"""

from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
