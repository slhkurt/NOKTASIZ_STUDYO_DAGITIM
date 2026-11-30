from datetime import datetime, timezone
from decimal import Decimal
from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class PayoutTransaction(Base):
    __tablename__ = "payout_transactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    payout_request_id: Mapped[int] = mapped_column(ForeignKey("payout_requests.id", ondelete="CASCADE"), unique=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    external_reference: Mapped[str] = mapped_column(String(160), nullable=False)
    receipt_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    processed_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
