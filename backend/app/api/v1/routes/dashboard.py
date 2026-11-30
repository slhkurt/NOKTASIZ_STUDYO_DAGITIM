from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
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
    return {
        "artists": artist_count,
        "songs": {"total": total_songs, "live": live_songs, "draft": draft_songs, "pending_review": pending_songs},
        "streaming": {"available": False, "message": "Henüz platform raporu bağlantısı bulunmuyor."},
        "royalties": {"available": False, "message": "Henüz doğrulanmış gelir raporu bulunmuyor."}
    }
