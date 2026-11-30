import re
import unicodedata
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.ai_generation_log import AIGenerationLog
from app.models.artist import Artist
from app.models.promotional_content import PromotionalContent
from app.models.seo_plan import SeoPlan
from app.models.song import Song
from app.models.user import User
from app.schemas.seo import PromotionalContentUpdate, SeoGenerateRequest

router = APIRouter()
GENERATION_MODE = "local_template"

def owned_song(db: Session, song_id: int, user: User):
    song = db.scalar(select(Song).join(Artist).where(Song.id == song_id, Artist.user_id == user.id))
    if not song:
        raise HTTPException(status_code=404, detail="Şarkı bulunamadı.")
    artist = db.get(Artist, song.artist_id)
    return song, artist

def slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "", normalized)

def build_content(song: Song, artist: Artist, language: str):
    title = song.title.strip()
    artist_name = artist.stage_name.strip()
    genre = (song.genre or ("rap" if language == "tr" else "music")).strip()
    if language == "tr":
        youtube_title = f"{artist_name} - {title} | Resmi Müzik"
        youtube_description = f"{artist_name} - {title}\n\n{genre} türündeki bu çalışmayı dinlediğin için teşekkürler.\n\nSanatçı: {artist_name}\nŞarkı: {title}\nTür: {genre}\n\nYeni yayınlar ve duyurular için sanatçının resmi hesaplarını takip edebilirsin.\n\n#NOKTASIZ #{slug(artist_name)} #{slug(title)} #{slug(genre)}"
        playlist_pitch = f"{artist_name} tarafından yayımlanan “{title}”, {genre} türünde bir çalışmadır. Parça; sanatçının müzikal yönünü ve anlatımını yansıtır. Dinleyici kitlesi ve çalma listesi uyumu açısından değerlendirmeniz için paylaşılır."
        instagram = f"{title} yayında.\n{genre} ruhunu taşıyan yeni çalışmamı dinle.\n\n#{slug(artist_name)} #{slug(title)} #NOKTASIZ #YeniMüzik"
        tiktok = f"{title} yayında. Bu parçadan en sevdiğin bölümü paylaş. #{slug(title)} #NOKTASIZ #TürkçeMüzik"
        press = f"{artist_name}, “{title}” isimli yeni çalışmasını dinleyicilerle buluşturuyor. {genre} çizgisindeki eser, sanatçının müzikal üretim yolculuğunun yeni adımlarından biri olarak yayımlandı."
    else:
        youtube_title = f"{artist_name} - {title} | Official Music"
        youtube_description = f"{artist_name} - {title}\n\nThank you for listening to this {genre} release.\n\nArtist: {artist_name}\nTrack: {title}\nGenre: {genre}\n\nFollow the artist's official channels for new releases and updates.\n\n#NOKTASIZ #{slug(artist_name)} #{slug(title)} #{slug(genre)}"
        playlist_pitch = f"“{title}” by {artist_name} is a {genre} release presenting the artist's current sound and creative direction. Shared for editorial consideration and playlist-fit evaluation."
        instagram = f"{title} is out now.\nA new {genre} release from {artist_name}.\n\n#{slug(artist_name)} #{slug(title)} #NOKTASIZ #NewMusic"
        tiktok = f"{title} is out now. Share your favorite moment from the track. #{slug(title)} #NOKTASIZ #NewMusic"
        press = f"{artist_name} introduces a new release, “{title}”. The {genre} track marks another step in the artist's ongoing creative journey."
    keywords = list(dict.fromkeys([artist_name, title, genre, f"{artist_name} {title}", "NOKTASIZ", "new music" if language == "en" else "yeni müzik"]))
    hashtags = list(dict.fromkeys(["#NOKTASIZ", "#" + slug(artist_name), "#" + slug(title), "#" + slug(genre), "#NewMusic" if language == "en" else "#YeniMüzik"]))
    return {
        "youtube_title": youtube_title[:200], "youtube_description": youtube_description,
        "playlist_pitch": playlist_pitch, "keywords": keywords, "hashtags": hashtags,
        "contents": [
            ("youtube", "description", youtube_description),
            ("spotify", "playlist_pitch", playlist_pitch),
            ("instagram", "caption", instagram),
            ("tiktok", "caption", tiktok),
            ("press", "press_release", press),
        ]
    }

def serialize_plan(db: Session, plan: SeoPlan):
    contents = db.scalars(select(PromotionalContent).where(PromotionalContent.seo_plan_id == plan.id).order_by(PromotionalContent.id)).all()
    return {
        "id": plan.id, "song_id": plan.song_id, "language": plan.language,
        "youtube_title": plan.youtube_title, "youtube_description": plan.youtube_description,
        "keywords": plan.keywords, "hashtags": plan.hashtags, "playlist_pitch": plan.playlist_pitch,
        "generation_mode": plan.generation_mode, "created_at": plan.created_at,
        "contents": [{"id": c.id, "channel": c.channel, "content_type": c.content_type, "body": c.body, "generation_mode": c.generation_mode} for c in contents]
    }

@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_seo_content(payload: SeoGenerateRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    song, artist = owned_song(db, payload.song_id, user)
    result = build_content(song, artist, payload.language)
    plan = SeoPlan(user_id=user.id, song_id=song.id, language=payload.language, youtube_title=result["youtube_title"], youtube_description=result["youtube_description"], keywords=result["keywords"], hashtags=result["hashtags"], playlist_pitch=result["playlist_pitch"], generation_mode=GENERATION_MODE)
    db.add(plan)
    db.flush()
    for channel, content_type, body in result["contents"]:
        db.add(PromotionalContent(user_id=user.id, song_id=song.id, seo_plan_id=plan.id, channel=channel, content_type=content_type, body=body, generation_mode=GENERATION_MODE))
    db.add(AIGenerationLog(user_id=user.id, song_id=song.id, provider=GENERATION_MODE, status="completed", prompt_summary=f"Template content pack generated for {payload.language}"))
    db.commit()
    db.refresh(plan)
    return serialize_plan(db, plan)

@router.get("/plans")
def list_seo_plans(song_id: int | None = None, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    query = select(SeoPlan).where(SeoPlan.user_id == user.id)
    if song_id is not None:
        query = query.where(SeoPlan.song_id == song_id)
    plans = db.scalars(query.order_by(SeoPlan.created_at.desc())).all()
    return [serialize_plan(db, plan) for plan in plans]

@router.get("/plans/{plan_id}")
def get_seo_plan(plan_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    plan = db.scalar(select(SeoPlan).where(SeoPlan.id == plan_id, SeoPlan.user_id == user.id))
    if not plan:
        raise HTTPException(status_code=404, detail="SEO planı bulunamadı.")
    return serialize_plan(db, plan)

@router.patch("/contents/{content_id}")
def update_promotional_content(content_id: int, payload: PromotionalContentUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    content = db.scalar(select(PromotionalContent).where(PromotionalContent.id == content_id, PromotionalContent.user_id == user.id))
    if not content:
        raise HTTPException(status_code=404, detail="Tanıtım içeriği bulunamadı.")
    content.body = payload.body
    db.commit()
    db.refresh(content)
    return {"id": content.id, "channel": content.channel, "content_type": content.content_type, "body": content.body, "generation_mode": content.generation_mode, "updated_at": content.updated_at}
