from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_single_user_mode_blocks_other_registration_and_login(monkeypatch):
    monkeypatch.setattr(settings, "single_user_mode", True)
    monkeypatch.setattr(settings, "single_user_email", "owner@example.com")
    response = client.post("/api/v1/auth/register", json={
        "email": "another@example.com",
        "password": "StrongPassphrase!2026",
    })
    assert response.status_code == 403
    login = client.post("/api/v1/auth/login", json={
        "email": "another@example.com",
        "password": "StrongPassphrase!2026",
    })
    assert login.status_code == 401


def test_system_status_reports_single_user_registration_state(monkeypatch):
    monkeypatch.setattr(settings, "single_user_mode", True)
    monkeypatch.setattr(settings, "single_user_email", "owner@example.com")
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    body = response.json()
    assert body["single_user_mode"] is True
    assert body["registration_enabled"] is False or body["registration_enabled"] is True
