from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.artist import Artist
from app.models.user import User
from app.schemas.artist import ArtistCreate, ArtistResponse, ArtistUpdate

router = APIRouter()

@router.get("", response_model=list[ArtistResponse])
def list_artists(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return list(db.scalars(select(Artist).where(Artist.user_id == user.id).order_by(Artist.created_at.desc())))

@router.post("", response_model=ArtistResponse, status_code=status.HTTP_201_CREATED)
def create_artist(payload: ArtistCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = Artist(user_id=user.id, **payload.model_dump())
    db.add(artist)
    db.commit()
    db.refresh(artist)
    return artist

@router.get("/{artist_id}", response_model=ArtistResponse)
def get_artist(artist_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    return artist

@router.patch("/{artist_id}", response_model=ArtistResponse)
def update_artist(artist_id: int, payload: ArtistUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(artist, key, value)
    db.commit()
    db.refresh(artist)
    return artist

@router.delete("/{artist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_artist(artist_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    artist = db.scalar(select(Artist).where(Artist.id == artist_id, Artist.user_id == user.id))
    if not artist:
        raise HTTPException(status_code=404, detail="Sanatçı profili bulunamadı.")
    db.delete(artist)
    db.commit()
