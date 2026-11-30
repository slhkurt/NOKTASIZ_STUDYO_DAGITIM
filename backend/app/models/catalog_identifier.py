from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base


class CatalogIdentifier(Base):
    __tablename__ = "catalog_identifiers"
    __table_args__ = (UniqueConstraint("identifier_type", "value", name="uq_catalog_identifier_type_value"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    identifier_type: Mapped[str] = mapped_column(String(8), nullable=False, index=True)
    value: Mapped[str] = mapped_column(String(13), nullable=False, unique=True)
    song_id: Mapped[int | None] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), nullable=True, index=True)
    album_id: Mapped[int | None] = mapped_column(ForeignKey("albums.id", ondelete="CASCADE"), nullable=True, index=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="provided_unverified", nullable=False)
    assigned_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
