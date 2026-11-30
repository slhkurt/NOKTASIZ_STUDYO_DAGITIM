"""Add platform artist profile management.

Revision ID: 0008_artist_platform_profiles
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_artist_platform_profiles"
down_revision = "0007_analytics_imports"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "platform_artist_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("platform_id", sa.Integer(), sa.ForeignKey("platforms.id"), nullable=False),
        sa.Column("profile_url", sa.String(length=1000), nullable=False),
        sa.Column("platform_artist_id", sa.String(length=160), nullable=True),
        sa.Column("verification_status", sa.String(length=24), nullable=False, server_default="unverified"),
        sa.Column("last_updated", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("artist_id", "platform_id", name="uq_artist_platform_profile"),
    )
    op.create_index("ix_platform_artist_profiles_artist_id", "platform_artist_profiles", ["artist_id"])
    op.create_table(
        "artist_profile_verifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("profile_id", sa.Integer(), sa.ForeignKey("platform_artist_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("request_reference", sa.String(length=500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_artist_profile_verifications_profile_id", "artist_profile_verifications", ["profile_id"])

def downgrade() -> None:
    op.drop_index("ix_artist_profile_verifications_profile_id", table_name="artist_profile_verifications")
    op.drop_table("artist_profile_verifications")
    op.drop_index("ix_platform_artist_profiles_artist_id", table_name="platform_artist_profiles")
    op.drop_table("platform_artist_profiles")
