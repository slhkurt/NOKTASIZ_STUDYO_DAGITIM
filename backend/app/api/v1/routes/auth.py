from datetime import datetime, timezone
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, token_digest, verify_password
from app.database.session import get_db
from app.models.user import User, UserSession
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

router = APIRouter()
COOKIE_NAME = "noktasiz_refresh"

def set_refresh_cookie(response: Response, token: str):
    response.set_cookie(COOKIE_NAME, token, httponly=True, secure=settings.app_env == "production", samesite="lax", max_age=settings.refresh_token_expire_days * 86400, path="/api/v1/auth")

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Bu e-posta adresi zaten kayıtlı.")
    user = User(email=email, password_hash=hash_password(payload.password), role="artist")
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı.")
    token, expires = create_refresh_token(user.id)
    db.add(UserSession(user_id=user.id, refresh_token_hash=token_digest(token), expires_at=expires))
    db.commit()
    set_refresh_cookie(response, token)
    return TokenResponse(access_token=create_access_token(user.id), user=user)

@router.post("/refresh", response_model=TokenResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=401, detail="Oturum yenileme bilgisi bulunamadı.")
    try:
        payload = decode_token(token, "refresh")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Oturum süresi dolmuş. Yeniden giriş yapın.")
    session = db.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_digest(token), UserSession.user_id == user_id, UserSession.revoked_at.is_(None)))
    user = db.get(User, user_id)
    now = datetime.now(timezone.utc)
    if not session or not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Oturum geçersiz. Yeniden giriş yapın.")
    expiry = session.expires_at
    if expiry.tzinfo is None:
        expiry = expiry.replace(tzinfo=timezone.utc)
    if expiry <= now:
        session.revoked_at = now
        db.commit()
        raise HTTPException(status_code=401, detail="Oturum süresi dolmuş. Yeniden giriş yapın.")
    session.revoked_at = now
    new_token, expires = create_refresh_token(user.id)
    db.add(UserSession(user_id=user.id, refresh_token_hash=token_digest(new_token), expires_at=expires))
    db.commit()
    set_refresh_cookie(response, new_token)
    return TokenResponse(access_token=create_access_token(user.id), user=user)

@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        session = db.scalar(select(UserSession).where(UserSession.refresh_token_hash == token_digest(token), UserSession.revoked_at.is_(None)))
        if session:
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()
    response.delete_cookie(COOKIE_NAME, path="/api/v1/auth", httponly=True, secure=settings.app_env == "production", samesite="lax")
    return response

@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(__import__("app.api.deps", fromlist=["get_current_user"]).get_current_user)):
    return user
