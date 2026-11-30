"""Create song catalogue.

Revision ID: 0003_songs
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_songs"
down_revision = "0002_users_artists"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table("songs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("release_type", sa.String(length=16), nullable=False, server_default="single"),
        sa.Column("genre", sa.String(length=80), nullable=True),
        sa.Column("language", sa.String(length=10), nullable=True),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("explicit", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="draft"),
        sa.Column("isrc", sa.String(length=12), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("isrc", name="uq_songs_isrc"))
    op.create_index("ix_songs_artist_id", "songs", ["artist_id"])
    op.create_index("ix_songs_status", "songs", ["status"])

def downgrade() -> None:
    op.drop_index("ix_songs_status", table_name="songs")
    op.drop_index("ix_songs_artist_id", table_name="songs")
    op.drop_table("songs")
