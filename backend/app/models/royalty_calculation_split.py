from decimal import Decimal
from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base


class RoyaltyCalculationSplit(Base):
    __tablename__ = "royalty_calculation_splits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calculation_item_id: Mapped[int] = mapped_column(ForeignKey("royalty_calculation_items.id", ondelete="CASCADE"), index=True, nullable=False)
    beneficiary_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    share_bps: Mapped[int] = mapped_column(Integer, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 6), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
