"""Add public smart links and click tracking.

Revision ID: 0010_smart_links
"""
from alembic import op
import sqlalchemy as sa

revision = "0010_smart_links"
down_revision = "0009_seo_content_studio"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "smart_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("click_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug", name="uq_smart_links_slug"),
    )
    op.create_index("ix_smart_links_user_id", "smart_links", ["user_id"])
    op.create_index("ix_smart_links_song_id", "smart_links", ["song_id"])
    op.create_index("ix_smart_links_slug", "smart_links", ["slug"])
    op.create_table(
        "smart_link_destinations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("smart_link_id", sa.Integer(), sa.ForeignKey("smart_links.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("url", sa.String(length=1500), nullable=False),
        sa.UniqueConstraint("smart_link_id", "platform_id", name="uq_smart_link_platform"),
    )
    op.create_index("ix_smart_link_destinations_smart_link_id", "smart_link_destinations", ["smart_link_id"])
    op.create_table(
        "smart_link_clicks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("smart_link_id", sa.Integer(), sa.ForeignKey("smart_links.id", ondelete="CASCADE"), nullable=False),
        sa.Column("destination_id", sa.Integer(), sa.ForeignKey("smart_link_destinations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("referrer", sa.String(length=1000), nullable=True),
        sa.Column("user_agent", sa.String(length=500), nullable=True),
        sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_smart_link_clicks_smart_link_id", "smart_link_clicks", ["smart_link_id"])

def downgrade() -> None:
    op.drop_index("ix_smart_link_clicks_smart_link_id", table_name="smart_link_clicks")
    op.drop_table("smart_link_clicks")
    op.drop_index("ix_smart_link_destinations_smart_link_id", table_name="smart_link_destinations")
    op.drop_table("smart_link_destinations")
    op.drop_index("ix_smart_links_slug", table_name="smart_links")
    op.drop_index("ix_smart_links_song_id", table_name="smart_links")
    op.drop_index("ix_smart_links_user_id", table_name="smart_links")
    op.drop_table("smart_links")
