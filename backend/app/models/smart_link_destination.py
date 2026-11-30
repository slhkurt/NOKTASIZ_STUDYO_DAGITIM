from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base

class SmartLinkDestination(Base):
    __tablename__ = "smart_link_destinations"
    __table_args__ = (UniqueConstraint("smart_link_id", "platform_id", name="uq_smart_link_platform"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    smart_link_id: Mapped[int] = mapped_column(ForeignKey("smart_links.id", ondelete="CASCADE"), index=True, nullable=False)
    platform_id: Mapped[int] = mapped_column(ForeignKey("platforms.id"), nullable=False)
    url: Mapped[str] = mapped_column(String(1500), nullable=False)
