import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _production_settings(**overrides):
    values = {
        "app_env": "production",
        "app_version": "3.2.0",
        "single_user_mode": True,
        "single_user_email": "owner@example.com",
        "secret_key": "a-secure-random-production-secret-value-0123456789",
        "database_url": "postgresql+psycopg://app:password@db:5432/app",
        "cors_origins": "https://studio.example.com",
        "public_app_url": "https://studio.example.com",
        "smtp_host": "smtp.example.com",
        "smtp_from_email": "no-reply@example.com",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_production_settings_accept_explicit_secure_configuration():
    config = _production_settings()
    assert config.app_env == "production"
    assert config.cors_origin_list == ["https://studio.example.com"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"single_user_mode": False},
        {"single_user_email": None},
        {"secret_key": "development-only-secret-key-change-before-production-2026"},
        {"database_url": "sqlite:///./local.db"},
        {"database_url": "mysql://app:password@db/app"},
        {"cors_origins": "*"},
        {"cors_origins": "http://studio.example.com"},
        {"public_app_url": "http://studio.example.com"},
        {"smtp_host": None},
        {"smtp_from_email": None},
        {"smtp_starttls": False},
    ],
)
def test_production_settings_reject_insecure_or_incomplete_values(overrides):
    with pytest.raises(ValidationError):
        _production_settings(**overrides)
