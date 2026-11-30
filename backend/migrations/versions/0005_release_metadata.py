"""Add release metadata, rights declarations and version history.

Revision ID: 0005_release_metadata
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_release_metadata"
down_revision = "0004_song_assets"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "albums",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("artist_id", sa.Integer(), sa.ForeignKey("artists.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("release_type", sa.String(length=16), nullable=False, server_default="album"),
        sa.Column("upc", sa.String(length=13), nullable=True),
        sa.Column("release_date", sa.Date(), nullable=True),
        sa.Column("label", sa.String(length=160), nullable=True),
        sa.Column("copyright_owner", sa.String(length=160), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("upc", name="uq_albums_upc"),
    )
    op.create_index("ix_albums_artist_id", "albums", ["artist_id"])
    with op.batch_alter_table("songs") as batch_op:
        batch_op.add_column(sa.Column("alternate_title", sa.String(length=200), nullable=True))
        batch_op.add_column(sa.Column("album_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key("fk_songs_album_id_albums", "albums", ["album_id"], ["id"], ondelete="SET NULL")
        batch_op.add_column(sa.Column("subgenre", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("lyrics", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("composer", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("lyricist", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("producer", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("label", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("copyright_owner", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("phonogram_copyright", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("copyright_notice", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("original_release_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("version", sa.String(length=80), nullable=True))
        batch_op.add_column(sa.Column("recording_language", sa.String(length=10), nullable=True))
        batch_op.add_column(sa.Column("release_timezone", sa.String(length=64), nullable=True))
        batch_op.create_index("ix_songs_album_id", ["album_id"])
    op.create_table(
        "song_contributors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("ix_song_contributors_song_id", "song_contributors", ["song_id"])
    op.create_table(
        "song_rights",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_confirmation", sa.Boolean(), nullable=False),
        sa.Column("distribution_permission", sa.Boolean(), nullable=False),
        sa.Column("samples_cleared", sa.Boolean(), nullable=False),
        sa.Column("beats_licensed", sa.Boolean(), nullable=False),
        sa.Column("contract_version", sa.String(length=32), nullable=False),
        sa.Column("accepted_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("song_id", name="uq_song_rights_song_id"),
    )
    op.create_table(
        "metadata_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("song_id", sa.Integer(), sa.ForeignKey("songs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("changed_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("song_id", "version_number", name="uq_metadata_versions_song_version"),
    )
    op.create_index("ix_metadata_versions_song_id", "metadata_versions", ["song_id"])

def downgrade() -> None:
    op.drop_index("ix_metadata_versions_song_id", table_name="metadata_versions")
    op.drop_table("metadata_versions")
    op.drop_table("song_rights")
    op.drop_index("ix_song_contributors_song_id", table_name="song_contributors")
    op.drop_table("song_contributors")
    with op.batch_alter_table("songs") as batch_op:
        batch_op.drop_index("ix_songs_album_id")
        batch_op.drop_constraint("fk_songs_album_id_albums", type_="foreignkey")
        for column in ["release_timezone", "recording_language", "version", "original_release_date", "copyright_notice", "phonogram_copyright", "copyright_owner", "label", "producer", "lyricist", "composer", "lyrics", "subgenre", "album_id", "alternate_title"]:
            batch_op.drop_column(column)
    op.drop_index("ix_albums_artist_id", table_name="albums")
    op.drop_table("albums")
