from functools import lru_cache
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "NOKTASIZ STÜDYO / DAĞITIM"
    app_env: str = "development"
    app_version: str = "3.2.0"
    single_user_mode: bool = False
    single_user_email: str | None = None
    api_v1_prefix: str = "/api/v1"
    secret_key: str = "development-only-secret-key-change-before-production-2026"
    access_token_expire_minutes: int = 20
    refresh_token_expire_days: int = 14
    database_url: str = "sqlite:///./noktasiz_dev.db"
    cors_origins: str = "http://localhost:5173"
    media_storage_path: str = "./media"
    max_audio_upload_bytes: int = 524288000
    max_cover_upload_bytes: int = 15728640
    max_artist_image_upload_bytes: int = 5242880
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
    distribution_provider_code: str | None = None
    distribution_provider_api_base_url: str | None = None
    distribution_provider_api_token: str | None = None
    distribution_provider_webhook_secret: str | None = None
    distribution_provider_sandbox: bool = True
    ddex_ern_schema_version: str = "4.3.2"
    ddex_ern_avs_version: str = "11"
    ddex_ern_xsd_path: str | None = "./ddex-schemas/ern432/release-notification.xsd"
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False, extra="ignore")

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.app_env.lower() == "production":
            if not self.single_user_mode or not self.single_user_email:
                raise ValueError("Production requires SINGLE_USER_MODE=true and SINGLE_USER_EMAIL for the private artist workspace.")
            if self.secret_key == "development-only-secret-key-change-before-production-2026" or len(self.secret_key) < 32:
                raise ValueError("Production SECRET_KEY must be a unique random value of at least 32 characters.")
            if not self.database_url.startswith(("postgresql://", "postgresql+psycopg://")):
                raise ValueError("Production DATABASE_URL must use PostgreSQL.")
            if not self.cors_origin_list or "*" in self.cors_origin_list:
                raise ValueError("Production CORS_ORIGINS must list explicit trusted origins.")
            if any(not origin.startswith("https://") for origin in self.cors_origin_list):
                raise ValueError("Production CORS origins must use HTTPS.")
            if not self.public_app_url.startswith("https://"):
                raise ValueError("Production PUBLIC_APP_URL must use HTTPS.")
            if not self.smtp_host or not self.smtp_from_email or not self.smtp_starttls:
                raise ValueError("Production transactional SMTP with STARTTLS must be configured.")
            provider_values = [self.distribution_provider_code, self.distribution_provider_api_base_url, self.distribution_provider_api_token, self.distribution_provider_webhook_secret]
            if any(provider_values):
                if not all(provider_values):
                    raise ValueError("Distribution partner configuration must be complete when any partner setting is supplied.")
                if not self.distribution_provider_api_base_url.startswith("https://"):
                    raise ValueError("Distribution partner API URL must use HTTPS.")
                if len(self.distribution_provider_api_token) < 32 or len(self.distribution_provider_webhook_secret) < 32:
                    raise ValueError("Distribution partner credentials must contain at least 32 characters.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
