"""Add immutable royalty agreement snapshots.

Revision ID: 0018_royalty_agreement_versions
"""
from alembic import op
import sqlalchemy as sa

revision = "0018_royalty_agreement_versions"
down_revision = "0017_royalty_disputes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "royalty_agreement_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("changed_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("change_type", sa.String(length=32), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("song_id", "version_number", name="uq_royalty_agreement_song_version"),
    )
    op.create_index("ix_royalty_agreement_versions_song_id", "royalty_agreement_versions", ["song_id"])
    op.create_index("ix_royalty_agreement_versions_created_at", "royalty_agreement_versions", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_royalty_agreement_versions_created_at", table_name="royalty_agreement_versions")
    op.drop_index("ix_royalty_agreement_versions_song_id", table_name="royalty_agreement_versions")
    op.drop_table("royalty_agreement_versions")
