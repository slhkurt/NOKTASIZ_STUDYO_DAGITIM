from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class SmartLinkClick(Base):
    __tablename__ = "smart_link_clicks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    smart_link_id: Mapped[int] = mapped_column(ForeignKey("smart_links.id", ondelete="CASCADE"), index=True, nullable=False)
    destination_id: Mapped[int | None] = mapped_column(ForeignKey("smart_link_destinations.id", ondelete="SET NULL"), nullable=True)
    referrer: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    clicked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
