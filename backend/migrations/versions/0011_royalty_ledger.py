"""Add royalty calculation ledger.

Revision ID: 0011_royalty_ledger
"""
from alembic import op
import sqlalchemy as sa

revision = "0011_royalty_ledger"
down_revision = "0010_smart_links"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "royalty_calculations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("revenue_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("commission_rate_bps", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="estimate"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("report_id", name="uq_royalty_calculation_report"),
        sa.CheckConstraint("commission_rate_bps >= 0 AND commission_rate_bps <= 10000", name="ck_royalty_commission_rate_range"),
    )
    op.create_index("ix_royalty_calculations_user_id", "royalty_calculations", ["user_id"])
    op.create_table(
        "royalty_calculation_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("calculation_id", sa.Integer(), sa.ForeignKey("royalty_calculations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("report_item_id", sa.Integer(), sa.ForeignKey("revenue_report_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("metric_date", sa.Date(), nullable=False),
        sa.Column("streams", sa.BigInteger(), nullable=False),
        sa.Column("gross_revenue", sa.Numeric(18, 6), nullable=False),
        sa.Column("commission_amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("artist_share_amount", sa.Numeric(18, 6), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.UniqueConstraint("calculation_id", "report_item_id", name="uq_royalty_calc_report_item"),
    )
    op.create_index("ix_royalty_calculation_items_calculation_id", "royalty_calculation_items", ["calculation_id"])
    op.create_index("ix_royalty_calculation_items_song_id", "royalty_calculation_items", ["song_id"])

def downgrade() -> None:
    op.drop_index("ix_royalty_calculation_items_song_id", table_name="royalty_calculation_items")
    op.drop_index("ix_royalty_calculation_items_calculation_id", table_name="royalty_calculation_items")
    op.drop_table("royalty_calculation_items")
    op.drop_index("ix_royalty_calculations_user_id", table_name="royalty_calculations")
    op.drop_table("royalty_calculations")
