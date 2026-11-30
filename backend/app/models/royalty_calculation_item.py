from datetime import date
from decimal import Decimal
from sqlalchemy import BigInteger, Date, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class RoyaltyCalculationItem(Base):
    __tablename__ = "royalty_calculation_items"
    __table_args__ = (UniqueConstraint("calculation_id", "report_item_id", name="uq_royalty_calc_report_item"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calculation_id: Mapped[int] = mapped_column(ForeignKey("royalty_calculations.id", ondelete="CASCADE"), index=True, nullable=False)
    report_item_id: Mapped[int] = mapped_column(ForeignKey("revenue_report_items.id", ondelete="CASCADE"), nullable=False)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), index=True, nullable=False)
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    streams: Mapped[int] = mapped_column(BigInteger, nullable=False)
    gross_revenue: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    commission_amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    artist_share_amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
