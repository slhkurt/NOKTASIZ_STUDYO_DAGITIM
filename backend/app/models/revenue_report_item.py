from datetime import date
from decimal import Decimal
from sqlalchemy import BigInteger, Date, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class RevenueReportItem(Base):
    __tablename__ = "revenue_report_items"
    __table_args__ = (UniqueConstraint("report_id", "source_row", name="uq_revenue_item_report_row"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("revenue_reports.id", ondelete="CASCADE"), index=True, nullable=False)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), index=True, nullable=False)
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    streams: Mapped[int] = mapped_column(BigInteger, nullable=False)
    gross_revenue: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
