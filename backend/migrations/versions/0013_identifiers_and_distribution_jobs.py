"""Add auditable catalog identifiers and internal distribution job tracking.

Revision ID: 0013_identifiers_and_distribution_jobs
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_identifiers_and_distribution_jobs"
down_revision = "0012_email_action_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "catalog_identifiers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("identifier_type", sa.String(length=8), nullable=False),
        sa.Column("value", sa.String(length=13), nullable=False, unique=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=True),
        sa.Column("album_id", sa.Integer(), sa.ForeignKey("albums.id", ondelete="CASCADE"), nullable=True),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="provided_unverified"),
        sa.Column("assigned_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("identifier_type", "value", name="uq_catalog_identifier_type_value"),
    )
    op.create_index("ix_catalog_identifiers_identifier_type", "catalog_identifiers", ["identifier_type"])
    op.create_index("ix_catalog_identifiers_song_id", "catalog_identifiers", ["song_id"])
    op.create_index("ix_catalog_identifiers_album_id", "catalog_identifiers", ["album_id"])

    op.create_table(
        "distribution_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("distribution_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("distribution_items.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="awaiting_manual_review"),
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("request_id", "item_id", name="uq_distribution_job_request_item"),
    )
    op.create_index("ix_distribution_jobs_request_id", "distribution_jobs", ["request_id"])
    op.create_index("ix_distribution_jobs_status", "distribution_jobs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_distribution_jobs_status", table_name="distribution_jobs")
    op.drop_index("ix_distribution_jobs_request_id", table_name="distribution_jobs")
    op.drop_table("distribution_jobs")
    op.drop_index("ix_catalog_identifiers_album_id", table_name="catalog_identifiers")
    op.drop_index("ix_catalog_identifiers_song_id", table_name="catalog_identifiers")
    op.drop_index("ix_catalog_identifiers_identifier_type", table_name="catalog_identifiers")
    op.drop_table("catalog_identifiers")
