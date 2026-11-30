"""Add analytics and revenue report imports.

Revision ID: 0007_analytics_imports
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_analytics_imports"
down_revision = "0006_distribution_workflow"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "metric_import_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("rows_total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rows_imported", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("errors", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "platform_id", "file_sha256", name="uq_metric_import_user_platform_hash"),
    )
    op.create_index("ix_metric_import_jobs_user_id", "metric_import_jobs", ["user_id"])
    op.create_table(
        "revenue_reports",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("import_job_id", sa.Integer(), sa.ForeignKey("metric_import_jobs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("import_job_id", name="uq_revenue_reports_import_job_id"),
    )
    op.create_index("ix_revenue_reports_user_id", "revenue_reports", ["user_id"])
    op.create_table(
        "revenue_report_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("report_id", sa.Integer(), sa.ForeignKey("revenue_reports.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("metric_date", sa.Date(), nullable=False),
        sa.Column("streams", sa.BigInteger(), nullable=False),
        sa.Column("gross_revenue", sa.Numeric(18, 6), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.UniqueConstraint("report_id", "source_row", name="uq_revenue_item_report_row"),
    )
    op.create_index("ix_revenue_report_items_report_id", "revenue_report_items", ["report_id"])
    op.create_index("ix_revenue_report_items_song_id", "revenue_report_items", ["song_id"])
    op.create_table(
        "platform_metrics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("metric_date", sa.Date(), nullable=False),
        sa.Column("streams", sa.BigInteger(), nullable=False, server_default="0"),
        sa.UniqueConstraint("song_id", "platform_id", "metric_date", name="uq_platform_metric_song_platform_date"),
    )
    op.create_index("ix_platform_metrics_song_id", "platform_metrics", ["song_id"])

def downgrade() -> None:
    op.drop_index("ix_platform_metrics_song_id", table_name="platform_metrics")
    op.drop_table("platform_metrics")
    op.drop_index("ix_revenue_report_items_song_id", table_name="revenue_report_items")
    op.drop_index("ix_revenue_report_items_report_id", table_name="revenue_report_items")
    op.drop_table("revenue_report_items")
    op.drop_index("ix_revenue_reports_user_id", table_name="revenue_reports")
    op.drop_table("revenue_reports")
    op.drop_index("ix_metric_import_jobs_user_id", table_name="metric_import_jobs")
    op.drop_table("metric_import_jobs")
