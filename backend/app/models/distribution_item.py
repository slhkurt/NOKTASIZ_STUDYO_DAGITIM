from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database.session import Base

class DistributionItem(Base):
    __tablename__ = "distribution_items"
    __table_args__ = (UniqueConstraint("request_id", "platform_id", name="uq_distribution_item_request_platform"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("distribution_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="pending_review", nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    external_release_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    platform_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)
    request: Mapped["DistributionRequest"] = relationship(back_populates="items")
    platform: Mapped["Platform"] = relationship()
