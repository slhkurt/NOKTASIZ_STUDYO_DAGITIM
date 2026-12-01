import logging
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    token_digest,
    verify_password,
)
from app.database.session import get_db
from app.models.email_action_token import EmailActionToken
from app.models.user import User, UserSession
from app.schemas.auth import (
    EmailActionRequest,
    EmailChangeRequest,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordChangeRequest,
    RegisterRequest,
    TokenActionRequest,
    TokenResponse,
    UserResponse,
)
from app.services.email_delivery import send_email

router = APIRouter()
logger = logging.getLogger(__name__)
COOKIE_NAME = "noktasiz_refresh"


def set_refresh_cookie(response: Response, token: str):
    response.set_cookie(
        COOKIE_NAME,
        token,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 86400,
        path="/api/v1/auth",
    )


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _issue_email_token(db: Session, user: User, purpose: str, action_value: str | None = None) -> str:
    now = datetime.now(timezone.utc)
    old_tokens = db.scalars(
        select(EmailActionToken).where(
            EmailActionToken.user_id == user.id,
            EmailActionToken.purpose == purpose,
            EmailActionToken.used_at.is_(None),
        )
    ).all()
    for old in old_tokens:
        old.used_at = now

    raw_token = secrets.token_urlsafe(32)
    if purpose == "verify_email":
        expires_at = now + timedelta(hours=settings.email_verification_expire_hours)
    elif purpose == "change_email":
        expires_at = now + timedelta(hours=settings.email_verification_expire_hours)
    else:
        expires_at = now + timedelta(minutes=settings.password_reset_expire_minutes)
    db.add(
        EmailActionToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=token_digest(raw_token),
            action_value=action_value,
            expires_at=expires_at,
        )
    )
    db.flush()
    return raw_token


def _send_action_email(user: User, raw_token: str, purpose: str, recipient: str | None = None) -> bool:
    if purpose == "verify_email":
        url = f"{settings.public_app_url.rstrip('/')}/account/verify-email?token={raw_token}"
        subject = "NOKTASIZ STÜDYO e-posta doğrulama"
        body = (
            f"Merhaba,\n\nNOKTASIZ STÜDYO hesabının e-posta adresini doğrulamak için "
            f"aşağıdaki bağlantıyı aç:\n{url}\n\nBağlantı {settings.email_verification_expire_hours} saat geçerlidir. "
            "Bu isteği sen yapmadıysan e-postayı yok sayabilirsin."
        )
    elif purpose == "change_email":
        url = f"{settings.public_app_url.rstrip('/')}/account/confirm-email-change?token={raw_token}"
        subject = "NOKTASIZ STÜDYO yeni e-posta doğrulama"
        body = (
            f"Merhaba,\n\nHesabındaki yeni e-posta adresini doğrulamak için bağlantıyı aç:\n{url}\n\n"
            f"Bağlantı {settings.email_verification_expire_hours} saat geçerlidir. "
            "Bu isteği sen yapmadıysan e-postayı yok sayabilirsin."
        )
    else:
        url = f"{settings.public_app_url.rstrip('/')}/account/reset-password?token={raw_token}"
        subject = "NOKTASIZ STÜDYO şifre sıfırlama"
        body = (
            f"Merhaba,\n\nŞifreni yenilemek için aşağıdaki bağlantıyı aç:\n{url}\n\n"
            f"Bağlantı {settings.password_reset_expire_minutes} dakika geçerlidir. "
            "Bu isteği sen yapmadıysan e-postayı yok sayabilirsin."
        )
    return send_email(recipient or user.email, subject, body)


def _find_valid_action_token(db: Session, raw_token: str, purpose: str) -> tuple[EmailActionToken, User]:
    token = db.scalar(
        select(EmailActionToken).where(
            EmailActionToken.token_hash == token_digest(raw_token),
            EmailActionToken.purpose == purpose,
            EmailActionToken.used_at.is_(None),
        )
    )
    if not token or _utc(token.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Bağlantı geçersiz veya süresi dolmuş.")
    user = db.get(User, token.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="Bağlantı geçersiz veya süresi dolmuş.")
    return token, user


def _is_in_cooldown(db: Session, user: User, purpose: str) -> bool:
    latest = db.scalar(
        select(EmailActionToken)
        .where(EmailActionToken.user_id == user.id, EmailActionToken.purpose == purpose)
        .order_by(EmailActionToken.created_at.desc())
        .limit(1)
    )
    if not latest:
        return False
    return (datetime.now(timezone.utc) - _utc(latest.created_at)).total_seconds() < settings.email_action_cooldown_seconds


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if settings.single_user_mode:
        if not settings.single_user_email or email != settings.single_user_email.strip().lower():
            raise HTTPException(status_code=403, detail="Bu stüdyo özel kullanım için yapılandırılmıştır; yalnızca izin verilen hesap kaydolabilir.")
        if db.scalar(select(User.id).limit(1)):
            raise HTTPException(status_code=403, detail="Özel stüdyo hesabı zaten oluşturulmuş. Yeni kayıt kapalıdır.")
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="Bu e-posta adresi zaten kayıtlı.")
    if settings.app_env == "production" and (not settings.smtp_host or not settings.smtp_from_email):
        raise HTTPException(status_code=503, detail="Hesap doğrulama e-posta servisi yapılandırılmamış.")

    user = User(email=email, password_hash=hash_password(payload.password), role="artist")
    db.add(user)
    db.flush()
    raw_token = _issue_email_token(db, user, "verify_email")
    db.commit()
    db.refresh(user)
    try:
        _send_action_email(user, raw_token, "verify_email")
    except Exception:
        logger.exception("Verification email delivery failed for user_id=%s", user.id)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    if settings.single_user_mode and (not settings.single_user_email or payload.email.strip().lower() != settings.single_user_email.strip().lower()):
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı.")
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash) or not user.is_active:
        raise HTTPException(status_code=401, detail="E-posta veya şifre hatalı.")
    if settings.app_env == "production" and not user.is_verified:
        raise HTTPException(status_code=403, detail="Giriş yapmadan önce e-posta adresini doğrulamalısın.")
    token, expires = create_refresh_token(user.id)
    db.add(UserSession(user_id=user.id, refresh_token_hash=token_digest(token), expires_at=expires))
    db.commit()
    set_refresh_cookie(response, token)
    return TokenResponse(access_token=create_access_token(user.id), user=user)


@router.post("/verify-email")
def verify_email(payload: TokenActionRequest, db: Session = Depends(get_db)):
    token, user = _find_valid_action_token(db, payload.token, "verify_email")
    token.used_at = datetime.now(timezone.utc)
    user.is_verified = True
    db.commit()
    return {"message": "E-posta adresin doğrulandı. Artık giriş yapabilirsin.", "is_verified": True}


@router.post("/resend-verification")
def resend_verification(payload: EmailActionRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user and user.is_active and not user.is_verified and not _is_in_cooldown(db, user, "verify_email"):
        raw_token = _issue_email_token(db, user, "verify_email")
        db.commit()
        try:
            _send_action_email(user, raw_token, "verify_email")
        except Exception:
            logger.exception("Verification resend failed for user_id=%s", user.id)
    return {"message": "Adres kayıtlı ve doğrulama gerekiyorsa yeni bir bağlantı gönderilecektir."}


@router.post("/password-reset/request")
def request_password_reset(payload: EmailActionRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if user and user.is_active and not _is_in_cooldown(db, user, "password_reset"):
        raw_token = _issue_email_token(db, user, "password_reset")
        db.commit()
        try:
            _send_action_email(user, raw_token, "password_reset")
        except Exception:
            logger.exception("Password reset email delivery failed for user_id=%s", user.id)
    return {"message": "Adres kayıtlıysa şifre sıfırlama bağlantısı gönderilecektir."}


@router.post("/password-reset/confirm")
def confirm_password_reset(payload: PasswordResetConfirmRequest, db: Session = Depends(get_db)):
    token, user = _find_valid_action_token(db, payload.token, "password_reset")
    token.used_at = datetime.now(timezone.utc)
    user.password_hash = hash_password(payload.new_password)
    sessions = db.scalars(
        select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
    ).all()
    for session in sessions:
        session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "Şifren yenilendi. Güvenlik için tüm oturumlar kapatıldı."}


@router.post("/email/change/request")
def request_email_change(payload: EmailChangeRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Mevcut şifre hatalı.")
    new_email = str(payload.new_email).strip().lower()
    if new_email == user.email.lower():
        raise HTTPException(status_code=400, detail="Yeni e-posta mevcut adresinle aynı.")
    if db.scalar(select(User).where(User.email == new_email)):
        raise HTTPException(status_code=409, detail="Bu e-posta adresi başka bir hesapta kullanılıyor.")
    if _is_in_cooldown(db, user, "change_email"):
        raise HTTPException(status_code=429, detail="Yeni e-posta doğrulama isteği için lütfen biraz bekle.")
    raw_token = _issue_email_token(db, user, "change_email", action_value=new_email)
    db.commit()
    try:
        email_sent = _send_action_email(user, raw_token, "change_email", recipient=new_email)
    except Exception:
        logger.exception("Email change delivery failed for user_id=%s", user.id)
        email_sent = False
    return {"message": "Yeni e-posta adresine doğrulama bağlantısı gönderildi." if email_sent else "Doğrulama bağlantısı gönderilemedi. E-posta servisi yapılandırmasını kontrol et.", "email_sent": email_sent}


@router.post("/email/change/confirm")
def confirm_email_change(payload: TokenActionRequest, db: Session = Depends(get_db)):
    token, user = _find_valid_action_token(db, payload.token, "change_email")
    new_email = (token.action_value or "").strip().lower()
    if not new_email:
        raise HTTPException(status_code=400, detail="E-posta değişikliği isteği geçersiz.")
    if db.scalar(select(User).where(User.email == new_email, User.id != user.id)):
        raise HTTPException(status_code=409, detail="Bu e-posta adresi artık başka bir hesapta kullanılıyor.")
    token.used_at = datetime.now(timezone.utc)
    user.email = new_email
    user.is_verified = True
    now = datetime.now(timezone.utc)
    sessions = db.scalars(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))).all()
    for session in sessions:
        session.revoked_at = now
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=409, detail="E-posta adresi güncellenemedi. Adresin başka bir hesapta kullanılıyor olabilir.")
    return {"message": "E-posta adresin doğrulandı ve güncellendi. Güvenlik için tüm oturumlar kapatıldı.", "email": new_email}


@router.post("/password/change")
def change_password(payload: PasswordChangeRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Mevcut şifre hatalı.")
    if verify_password(payload.new_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Yeni şifre mevcut şifreden farklı olmalıdır.")
    user.password_hash = hash_password(payload.new_password)
    now = datetime.now(timezone.utc)
    sessions = db.scalars(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))).all()
    for session in sessions:
        session.revoked_at = now
    db.commit()
    return {"message": "Şifren güncellendi. Güvenlik için tüm oturumlar kapatıldı."}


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
    session = db.scalar(
        select(UserSession).where(
            UserSession.refresh_token_hash == token_digest(token),
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None),
        )
    )
    user = db.get(User, user_id)
    now = datetime.now(timezone.utc)
    if not session or not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Oturum geçersiz. Yeniden giriş yapın.")
    expiry = _utc(session.expires_at)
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
        session = db.scalar(
            select(UserSession).where(
                UserSession.refresh_token_hash == token_digest(token),
                UserSession.revoked_at.is_(None),
            )
        )
        if session:
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()
    response.delete_cookie(
        COOKIE_NAME,
        path="/api/v1/auth",
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
    )
    return response


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return user
