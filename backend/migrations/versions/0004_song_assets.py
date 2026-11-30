"""Add audio and cover asset metadata.

Revision ID: 0004_song_assets
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_song_assets"
down_revision = "0003_songs"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "song_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=512), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("bitrate", sa.Integer(), nullable=True),
        sa.Column("sample_rate", sa.Integer(), nullable=True),
        sa.Column("channels", sa.Integer(), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("song_id", "kind", name="uq_song_assets_song_kind"),
        sa.UniqueConstraint("storage_key", name="uq_song_assets_storage_key"),
    )
    op.create_index("ix_song_assets_song_id", "song_assets", ["song_id"])
    op.create_index("ix_song_assets_sha256", "song_assets", ["sha256"])

def downgrade() -> None:
    op.drop_index("ix_song_assets_sha256", table_name="song_assets")
    op.drop_index("ix_song_assets_song_id", table_name="song_assets")
    op.drop_table("song_assets")
