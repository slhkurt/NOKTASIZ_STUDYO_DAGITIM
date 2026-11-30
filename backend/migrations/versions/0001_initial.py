"""Initial schema baseline.

Revision ID: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # Domain tables are introduced with their owning feature migrations.
    pass

def downgrade() -> None:
    pass
