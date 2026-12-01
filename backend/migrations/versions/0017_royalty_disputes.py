"""Add royalty dispute cases and append-only event history.

Revision ID: 0017_royalty_disputes
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_royalty_disputes"
down_revision = "0016_royalty_split_invitations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "royalty_disputes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("split_id", sa.Integer(), sa.ForeignKey("song_royalty_splits.id", ondelete="SET NULL"), nullable=True),
        sa.Column("opened_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("respondent_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("subject", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="open"),
        sa.Column("resolution", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_royalty_disputes_song_id", "royalty_disputes", ["song_id"])
    op.create_index("ix_royalty_disputes_split_id", "royalty_disputes", ["split_id"])
    op.create_index("ix_royalty_disputes_status", "royalty_disputes", ["status"])
    op.create_table(
        "royalty_dispute_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dispute_id", sa.Integer(), sa.ForeignKey("royalty_disputes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_royalty_dispute_events_dispute_id", "royalty_dispute_events", ["dispute_id"])
    op.create_index("ix_royalty_dispute_events_created_at", "royalty_dispute_events", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_royalty_dispute_events_created_at", table_name="royalty_dispute_events")
    op.drop_index("ix_royalty_dispute_events_dispute_id", table_name="royalty_dispute_events")
    op.drop_table("royalty_dispute_events")
    op.drop_index("ix_royalty_disputes_status", table_name="royalty_disputes")
    op.drop_index("ix_royalty_disputes_split_id", table_name="royalty_disputes")
    op.drop_index("ix_royalty_disputes_song_id", table_name="royalty_disputes")
    op.drop_table("royalty_disputes")
