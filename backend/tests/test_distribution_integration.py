from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.security import create_refresh_token
from app.main import app

client = TestClient(app)


def test_distribution_integration_status_is_authenticated_and_never_exposes_partner_secrets(monkeypatch):
    monkeypatch.setattr(settings, "distribution_provider_code", "test-provider")
    monkeypatch.setattr(settings, "distribution_provider_api_base_url", "https://partner.example.test/api")
    monkeypatch.setattr(settings, "distribution_provider_api_token", "api-token-sentinel-value-that-must-not-leak")
    monkeypatch.setattr(settings, "distribution_provider_webhook_secret", "webhook-secret-sentinel-value-that-must-not-leak")

    email = "partner-readiness@example.com"
    registered = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"})
    assert registered.status_code == 201, registered.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = client.get("/api/v1/distribution/integration-status", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "adapter_pending"
    assert body["configured"] is True
    assert body["configured_fields"] == {
        "provider_code": True,
        "api_base_url": True,
        "api_token": True,
        "webhook_secret": True,
    }
    assert body["adapter_available"] is False
    assert body["live_delivery_enabled"] is False
    assert body["webhook_processing_enabled"] is False
    assert "api-token-sentinel-value-that-must-not-leak" not in response.text
    assert "webhook-secret-sentinel-value-that-must-not-leak" not in response.text


def test_distribution_integration_status_requires_authentication():
    response = client.get("/api/v1/distribution/integration-status")
    assert response.status_code == 401


def test_refresh_tokens_are_unique_when_issued_within_the_same_second():
    first, first_expiry = create_refresh_token(987654)
    second, second_expiry = create_refresh_token(987654)

    assert first != second
    assert first_expiry == second_expiry or abs((second_expiry - first_expiry).total_seconds()) < 1
