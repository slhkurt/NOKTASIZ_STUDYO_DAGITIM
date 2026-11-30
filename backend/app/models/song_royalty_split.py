from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database.session import Base


class SongRoyaltySplit(Base):
    __tablename__ = "song_royalty_splits"
    __table_args__ = (
        CheckConstraint("share_bps > 0 AND share_bps <= 10000", name="ck_song_royalty_split_share_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    song_id: Mapped[int] = mapped_column(ForeignKey("songs.id", ondelete="CASCADE"), index=True, nullable=False)
    beneficiary_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    share_bps: Mapped[int] = mapped_column(Integer, nullable=False)
