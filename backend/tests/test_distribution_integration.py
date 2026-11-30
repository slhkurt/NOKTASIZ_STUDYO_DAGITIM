from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_distribution_integration_status_is_authenticated_and_never_claims_live_delivery():
    email = "partner-readiness@example.com"
    registered = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"})
    assert registered.status_code == 201, registered.text
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    assert login.status_code == 200, login.text
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = client.get("/api/v1/distribution/integration-status", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["state"] == "awaiting_partner"
    assert body["configured"] is False
    assert body["adapter_available"] is False
    assert body["live_delivery_enabled"] is False
    assert body["webhook_processing_enabled"] is False
    assert set(body["configured_fields"]) == {"provider_code", "api_base_url", "api_token", "webhook_secret"}
    assert "api_token" not in str(body)
    assert "webhook_secret" not in str(body)


def test_distribution_integration_status_requires_authentication():
    response = client.get("/api/v1/distribution/integration-status")
    assert response.status_code == 401
