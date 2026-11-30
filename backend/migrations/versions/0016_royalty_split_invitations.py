"""Add consent-based royalty split invitations.

Revision ID: 0016_royalty_split_invitations
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_royalty_split_invitations"
down_revision = "0015_royalty_splits"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "royalty_split_invitations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invited_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("invited_email", sa.String(length=320), nullable=False),
        sa.Column("beneficiary_name", sa.String(length=160), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("share_bps", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accepted_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("share_bps > 0 AND share_bps <= 10000", name="ck_royalty_split_invitation_share_range"),
    )
    op.create_index("ix_royalty_split_invitations_song_id", "royalty_split_invitations", ["song_id"])
    op.create_index("ix_royalty_split_invitations_invited_email", "royalty_split_invitations", ["invited_email"])
    op.create_index("ix_royalty_split_invitations_status", "royalty_split_invitations", ["status"])


def downgrade() -> None:
    op.drop_index("ix_royalty_split_invitations_status", table_name="royalty_split_invitations")
    op.drop_index("ix_royalty_split_invitations_invited_email", table_name="royalty_split_invitations")
    op.drop_index("ix_royalty_split_invitations_song_id", table_name="royalty_split_invitations")
    op.drop_table("royalty_split_invitations")
