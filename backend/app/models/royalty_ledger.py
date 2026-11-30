from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class RoyaltyLedger(Base):
    __tablename__ = "royalty_ledger"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    statement_id: Mapped[int] = mapped_column(ForeignKey("royalty_statements.id", ondelete="CASCADE"), index=True, nullable=False)
    report_item_id: Mapped[int] = mapped_column(ForeignKey("revenue_report_items.id"), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id", ondelete="CASCADE"), nullable=False)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), nullable=False)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"), nullable=False)
    metric_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    gross_revenue: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    partner_deductions: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    taxes: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    distributable_net: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    commission_rate: Mapped[Decimal] = mapped_column(Numeric(7, 6), nullable=False)
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    artist_share: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
