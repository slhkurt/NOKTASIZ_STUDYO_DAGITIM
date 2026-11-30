from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base

class Song(Base):
    __tablename__ = "songs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), index=True, nullable=False)
    album_id: Mapped[int | None] = mapped_column(ForeignKey("albums.id", ondelete="SET NULL"), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    alternate_title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    release_type: Mapped[str] = mapped_column(String(16), default="single", nullable=False)
    genre: Mapped[str | None] = mapped_column(String(80), nullable=True)
    subgenre: Mapped[str | None] = mapped_column(String(80), nullable=True)
    language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    recording_language: Mapped[str | None] = mapped_column(String(10), nullable=True)
    lyrics: Mapped[str | None] = mapped_column(Text, nullable=True)
    release_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    release_timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    original_release_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    composer: Mapped[str | None] = mapped_column(String(160), nullable=True)
    lyricist: Mapped[str | None] = mapped_column(String(160), nullable=True)
    producer: Mapped[str | None] = mapped_column(String(160), nullable=True)
    label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    copyright_owner: Mapped[str | None] = mapped_column(String(160), nullable=True)
    phonogram_copyright: Mapped[str | None] = mapped_column(String(160), nullable=True)
    copyright_notice: Mapped[str | None] = mapped_column(String(160), nullable=True)
    version: Mapped[str | None] = mapped_column(String(80), nullable=True)
    explicit: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False, index=True)
    isrc: Mapped[str | None] = mapped_column(String(12), unique=True, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    artist: Mapped["Artist"] = relationship()
    album: Mapped["Album | None"] = relationship()
