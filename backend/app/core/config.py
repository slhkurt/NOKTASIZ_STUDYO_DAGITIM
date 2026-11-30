from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "NOKTASIZ STÜDYO / DAĞITIM"
    app_env: str = "development"
    app_version: str = "1.2.0"
    api_v1_prefix: str = "/api/v1"
    secret_key: str = "development-only-secret-key-change-before-production-2026"
    access_token_expire_minutes: int = 20
    refresh_token_expire_days: int = 14
    database_url: str = "sqlite:///./noktasiz_dev.db"
    cors_origins: str = "http://localhost:5173"
    media_storage_path: str = "./media"
    max_audio_upload_bytes: int = 524288000
    max_cover_upload_bytes: int = 15728640
    min_cover_dimension: int = 1400
    public_app_url: str = "http://localhost:5173"
    royalty_commission_rate_bps: int = Field(default=1500, ge=0, le=10000)
    smtp_host: str | None = None
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_starttls: bool = True
    email_verification_expire_hours: int = Field(default=24, ge=1, le=168)
    password_reset_expire_minutes: int = Field(default=30, ge=5, le=180)
    email_action_cooldown_seconds: int = Field(default=60, ge=10, le=3600)
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
