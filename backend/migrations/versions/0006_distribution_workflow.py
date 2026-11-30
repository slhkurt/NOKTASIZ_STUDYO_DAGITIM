"""Add platforms and adapter-based distribution request workflow.

Revision ID: 0006_distribution_workflow
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_distribution_workflow"
down_revision = "0005_release_metadata"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "platforms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("code", name="uq_platforms_code"),
    )
    op.create_table(
        "distribution_providers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("is_real_partner", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("code", name="uq_distribution_providers_code"),
    )
    op.bulk_insert(sa.table("platforms",
        sa.column("code", sa.String), sa.column("name", sa.String), sa.column("enabled", sa.Boolean)),
        [
            {"code": "spotify", "name": "Spotify", "enabled": True},
            {"code": "apple_music", "name": "Apple Music", "enabled": True},
            {"code": "youtube_music", "name": "YouTube Music", "enabled": True},
            {"code": "tiktok", "name": "TikTok", "enabled": True},
            {"code": "meta", "name": "Instagram / Facebook Music", "enabled": True},
        ])
    op.bulk_insert(sa.table("distribution_providers",
        sa.column("code", sa.String), sa.column("name", sa.String), sa.column("is_real_partner", sa.Boolean), sa.column("is_active", sa.Boolean)),
        [{"code": "internal_review", "name": "NOKTASIZ İç İnceleme", "is_real_partner": False, "is_active": True}])
    op.create_table(
        "distribution_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider_id", sa.Integer(), sa.ForeignKey("distribution_providers.id"), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending_review"),
        sa.Column("mode", sa.String(length=32), nullable=False, server_default="internal_review"),
        sa.Column("is_demo", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "idempotency_key", name="uq_distribution_user_idempotency"),
    )
    op.create_index("ix_distribution_requests_user_id", "distribution_requests", ["user_id"])
    op.create_index("ix_distribution_requests_artist_id", "distribution_requests", ["artist_id"])
    op.create_index("ix_distribution_requests_song_id", "distribution_requests", ["song_id"])
    op.create_index("ix_distribution_requests_status", "distribution_requests", ["status"])
    op.create_table(
        "distribution_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("distribution_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending_review"),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("external_release_id", sa.String(length=160), nullable=True),
        sa.Column("platform_url", sa.String(length=1000), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("request_id", "platform_id", name="uq_distribution_item_request_platform"),
    )
    op.create_index("ix_distribution_items_request_id", "distribution_items", ["request_id"])
    op.create_table(
        "distribution_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("request_id", sa.Integer(), sa.ForeignKey("distribution_requests.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("distribution_items.id", ondelete="CASCADE"), nullable=True),
        sa.Column("event_type", sa.String(length=48), nullable=False),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_distribution_events_request_id", "distribution_events", ["request_id"])

def downgrade() -> None:
    op.drop_index("ix_distribution_events_request_id", table_name="distribution_events")
    op.drop_table("distribution_events")
    op.drop_index("ix_distribution_items_request_id", table_name="distribution_items")
    op.drop_table("distribution_items")
    op.drop_index("ix_distribution_requests_status", table_name="distribution_requests")
    op.drop_index("ix_distribution_requests_song_id", table_name="distribution_requests")
    op.drop_index("ix_distribution_requests_artist_id", table_name="distribution_requests")
    op.drop_index("ix_distribution_requests_user_id", table_name="distribution_requests")
    op.drop_table("distribution_requests")
    op.drop_table("distribution_providers")
    op.drop_table("platforms")
