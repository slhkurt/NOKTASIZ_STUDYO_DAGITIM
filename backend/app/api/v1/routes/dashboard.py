from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.platform_metric import PlatformMetric
from app.models.revenue_report import RevenueReport
from app.models.revenue_report_item import RevenueReportItem
from app.models.song import Song
from app.models.user import User

router = APIRouter()

@router.get("/overview")
def dashboard_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist_ids = select(Artist.id).where(Artist.user_id == user.id)
    total_songs = db.scalar(select(func.count(Song.id)).where(Song.artist_id.in_(artist_ids))) or 0
    live_songs = db.scalar(select(func.count(Song.id)).where(Song.artist_id.in_(artist_ids), Song.status == "live")) or 0
    draft_songs = db.scalar(select(func.count(Song.id)).where(Song.artist_id.in_(artist_ids), Song.status == "draft")) or 0
    pending_songs = db.scalar(select(func.count(Song.id)).where(Song.artist_id.in_(artist_ids), Song.status == "pending_review")) or 0
    artist_count = db.scalar(select(func.count(Artist.id)).where(Artist.user_id == user.id)) or 0
    total_streams = db.scalar(
        select(func.coalesce(func.sum(PlatformMetric.streams), 0))
        .join(Song, PlatformMetric.song_id == Song.id)
        .join(Artist, Song.artist_id == Artist.id)
        .where(Artist.user_id == user.id)
    ) or 0
    revenue_rows = db.execute(
        select(RevenueReportItem.currency, func.sum(RevenueReportItem.gross_revenue))
        .join(RevenueReport, RevenueReportItem.report_id == RevenueReport.id)
        .where(RevenueReport.user_id == user.id)
        .group_by(RevenueReportItem.currency)
    ).all()
    return {
        "artists": artist_count,
        "songs": {"total": total_songs, "live": live_songs, "draft": draft_songs, "pending_review": pending_songs},
        "streaming": {"available": total_streams > 0, "total_streams": int(total_streams), "source": "imported_platform_reports" if total_streams > 0 else None, "message": "İçe aktarılan platform raporlarından hesaplandı." if total_streams > 0 else "Henüz dinlenme raporu içe aktarılmadı."},
        "royalties": {"available": bool(revenue_rows), "gross_reported_by_currency": [{"currency": currency, "amount": str(amount)} for currency, amount in revenue_rows], "message": "Bunlar kaynak raporlardaki brüt tutarlardır; net hakediş veya ödenebilir bakiye değildir." if revenue_rows else "Henüz gelir raporu içe aktarılmadı."}
    }
