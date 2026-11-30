from datetime import date, datetime, timezone
from decimal import Decimal
from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class RoyaltyStatement(Base):
    __tablename__ = "royalty_statements"
    __table_args__ = (UniqueConstraint("user_id", "artist_id", "period_start", "period_end", "currency", name="uq_royalty_statement_period"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    gross_revenue: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    partner_deductions: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    taxes: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    distributable_net: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(7, 6), nullable=False)
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    artist_share: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="pending_approval", nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
