"""Add song royalty split agreements and immutable calculation snapshots.

Revision ID: 0015_royalty_splits
"""
from alembic import op
import sqlalchemy as sa

revision = "0015_royalty_splits"
down_revision = "0014_song_rights_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "song_royalty_splits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("beneficiary_name", sa.String(length=160), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("share_bps", sa.Integer(), nullable=False),
        sa.CheckConstraint("share_bps > 0 AND share_bps <= 10000", name="ck_song_royalty_split_share_range"),
    )
    op.create_index("ix_song_royalty_splits_song_id", "song_royalty_splits", ["song_id"])
    op.create_table(
        "royalty_calculation_splits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("calculation_item_id", sa.Integer(), sa.ForeignKey("royalty_calculation_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("beneficiary_name", sa.String(length=160), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("share_bps", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
    )
    op.create_index("ix_royalty_calculation_splits_calculation_item_id", "royalty_calculation_splits", ["calculation_item_id"])


def downgrade() -> None:
    op.drop_index("ix_royalty_calculation_splits_calculation_item_id", table_name="royalty_calculation_splits")
    op.drop_table("royalty_calculation_splits")
    op.drop_index("ix_song_royalty_splits_song_id", table_name="song_royalty_splits")
    op.drop_table("song_royalty_splits")
