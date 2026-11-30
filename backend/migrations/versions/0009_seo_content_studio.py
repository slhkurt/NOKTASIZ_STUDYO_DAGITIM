"""Add SEO plans, promotional content and generation logs.

Revision ID: 0009_seo_content_studio
"""
from alembic import op
import sqlalchemy as sa

revision = "0009_seo_content_studio"
down_revision = "0008_artist_platform_profiles"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "seo_plans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("language", sa.String(length=10), nullable=False),
        sa.Column("youtube_title", sa.String(length=200), nullable=False),
        sa.Column("youtube_description", sa.Text(), nullable=False),
        sa.Column("keywords", sa.JSON(), nullable=False),
        sa.Column("hashtags", sa.JSON(), nullable=False),
        sa.Column("playlist_pitch", sa.Text(), nullable=False),
        sa.Column("generation_mode", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_seo_plans_user_id", "seo_plans", ["user_id"])
    op.create_index("ix_seo_plans_song_id", "seo_plans", ["song_id"])
    op.create_table(
        "promotional_contents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("seo_plan_id", sa.Integer(), sa.ForeignKey("seo_plans.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.String(length=32), nullable=False),
        sa.Column("content_type", sa.String(length=48), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("generation_mode", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_promotional_contents_user_id", "promotional_contents", ["user_id"])
    op.create_index("ix_promotional_contents_song_id", "promotional_contents", ["song_id"])
    op.create_index("ix_promotional_contents_seo_plan_id", "promotional_contents", ["seo_plan_id"])
    op.create_table(
        "ai_generation_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("prompt_summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_ai_generation_logs_user_id", "ai_generation_logs", ["user_id"])
    op.create_index("ix_ai_generation_logs_song_id", "ai_generation_logs", ["song_id"])

def downgrade() -> None:
    op.drop_index("ix_ai_generation_logs_song_id", table_name="ai_generation_logs")
    op.drop_index("ix_ai_generation_logs_user_id", table_name="ai_generation_logs")
    op.drop_table("ai_generation_logs")
    op.drop_index("ix_promotional_contents_seo_plan_id", table_name="promotional_contents")
    op.drop_index("ix_promotional_contents_song_id", table_name="promotional_contents")
    op.drop_index("ix_promotional_contents_user_id", table_name="promotional_contents")
    op.drop_table("promotional_contents")
    op.drop_index("ix_seo_plans_song_id", table_name="seo_plans")
    op.drop_index("ix_seo_plans_user_id", table_name="seo_plans")
    op.drop_table("seo_plans")
