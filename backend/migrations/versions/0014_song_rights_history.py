"""Add immutable rights declaration history.

Revision ID: 0014_song_rights_history
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_song_rights_history"
down_revision = "0013_identifiers_and_distribution_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "song_rights_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("accepted_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("owner_confirmation", sa.Boolean(), nullable=False),
        sa.Column("distribution_permission", sa.Boolean(), nullable=False),
        sa.Column("samples_cleared", sa.Boolean(), nullable=False),
        sa.Column("beats_licensed", sa.Boolean(), nullable=False),
        sa.Column("contract_version", sa.String(length=32), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_song_rights_history_song_id", "song_rights_history", ["song_id"])
    op.create_index("ix_song_rights_history_accepted_at", "song_rights_history", ["accepted_at"])


def downgrade() -> None:
    op.drop_index("ix_song_rights_history_accepted_at", table_name="song_rights_history")
    op.drop_index("ix_song_rights_history_song_id", table_name="song_rights_history")
    op.drop_table("song_rights_history")
