from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.song import Song
from app.models.user import User
from app.schemas.song import SongCreate, SongResponse, SongUpdate

router = APIRouter()
ALLOWED_FILTERS = {"draft", "pending_review", "processing", "live", "rejected", "failed"}

@router.get("", response_model=list[SongResponse])
def list_songs(status_filter: str | None = Query(default=None, alias="status"), db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if status_filter and status_filter not in ALLOWED_FILTERS:
        raise HTTPException(status_code=422, detail="Geçersiz şarkı durumu filtresi.")
    query = select(Song).join(Artist, Song.artist_id == Artist.id).where(Artist.user_id == user.id)
    if status_filter:
        query = query.where(Song.status == status_filter)
    return list(db.scalars(query.order_by(Song.created_at.desc())))

@router.post("", response_model=SongResponse, status_code=status.HTTP_201_CREATED)
def create_song(payload: SongCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == payload.artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    song = Song(**payload.model_dump())
    db.add(song)
    db.commit()
    db.refresh(song)
    return song

@router.get("/{song_id}", response_model=SongResponse)
def get_song(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    return song

@router.patch("/{song_id}", response_model=SongResponse)
def update_song(song_id: int, payload: SongUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(song, key, value)
    db.commit()
    db.refresh(song)
    return song

@router.delete("/{song_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_song(song_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    db.delete(song)
    db.commit()
