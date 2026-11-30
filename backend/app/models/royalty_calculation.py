from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class RoyaltyCalculation(Base):
    __tablename__ = "royalty_calculations"
    __table_args__ = (UniqueConstraint("report_id", name="uq_royalty_calculation_report"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    report_id: Mapped[int] = mapped_column(ForeignKey("revenue_reports.id", ondelete="CASCADE"), nullable=False)
    commission_rate_bps: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="estimate", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
