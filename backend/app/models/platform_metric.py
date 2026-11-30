from datetime import date
from sqlalchemy import BigInteger, Date, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class PlatformMetric(Base):
    __tablename__ = "platform_metrics"
    __table_args__ = (UniqueConstraint("song_id", "platform_id", "metric_date", name="uq_platform_metric_song_platform_date"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), index=True, nullable=False)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"), nullable=False)
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    streams: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
