from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base


class SongRightsHistory(Base):
    """Append-only snapshot of each rights declaration accepted by an artist."""
    __tablename__ = "song_rights_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), index=True, nullable=False)
    accepted_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    owner_confirmation: Mapped[bool] = mapped_column(Boolean, nullable=False)
    distribution_permission: Mapped[bool] = mapped_column(Boolean, nullable=False)
    samples_cleared: Mapped[bool] = mapped_column(Boolean, nullable=False)
    beats_licensed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    contract_version: Mapped[str] = mapped_column(String(32), nullable=False)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
