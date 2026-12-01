from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings

client = TestClient(app)


def _token_from_message(outbox):
    return outbox[-1]["body"].split("token=", 1)[1].strip().split()[0]


def test_email_verification_is_one_time_and_production_login_requires_it(monkeypatch):
    outbox = []
    monkeypatch.setattr(
        "app.api.v1.routes.auth.send_email",
        lambda recipient, subject, body: outbox.append({"recipient": recipient, "subject": subject, "body": body}) or True,
    )
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(settings, "smtp_from_email", "no-reply@example.test")

    registered = client.post("/api/v1/auth/register", json={"email": "verify-flow@example.com", "password": "StrongPassphrase!2026"})
    assert registered.status_code == 201
    assert registered.json()["is_verified"] is False
    assert outbox and outbox[-1]["recipient"] == "verify-flow@example.com"

    login = client.post("/api/v1/auth/login", json={"email": "verify-flow@example.com", "password": "StrongPassphrase!2026"})
    assert login.status_code == 403

    token = _token_from_message(outbox)
    verified = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verified.status_code == 200
    assert verified.json()["is_verified"] is True
    repeated = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert repeated.status_code == 400

    login = client.post("/api/v1/auth/login", json={"email": "verify-flow@example.com", "password": "StrongPassphrase!2026"})
    assert login.status_code == 200


def test_password_reset_revokes_sessions_and_hides_account_existence(monkeypatch):
    outbox = []
    monkeypatch.setattr(
        "app.api.v1.routes.auth.send_email",
        lambda recipient, subject, body: outbox.append({"recipient": recipient, "subject": subject, "body": body}) or True,
    )
    monkeypatch.setattr(settings, "app_env", "development")
    registered = client.post("/api/v1/auth/register", json={"email": "reset-flow@example.com", "password": "OldStrongPassphrase!2026"})
    assert registered.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": "reset-flow@example.com", "password": "OldStrongPassphrase!2026"})
    assert login.status_code == 200
    old_refresh_cookie = login.cookies.get("noktasiz_refresh")

    request = client.post("/api/v1/auth/password-reset/request", json={"email": "reset-flow@example.com"})
    assert request.status_code == 200
    assert outbox[-1]["subject"].startswith("NOKTASIZ STÜDYO şifre")
    token = _token_from_message(outbox)
    changed = client.post("/api/v1/auth/password-reset/confirm", json={"token": token, "new_password": "NewStrongPassphrase!2026"})
    assert changed.status_code == 200

    old_login = client.post("/api/v1/auth/login", json={"email": "reset-flow@example.com", "password": "OldStrongPassphrase!2026"})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"email": "reset-flow@example.com", "password": "NewStrongPassphrase!2026"})
    assert new_login.status_code == 200
    if old_refresh_cookie:
        stale_refresh = client.post("/api/v1/auth/refresh", cookies={"noktasiz_refresh": old_refresh_cookie})
        assert stale_refresh.status_code == 401

    unknown = client.post("/api/v1/auth/password-reset/request", json={"email": "not-registered@example.com"})
    assert unknown.status_code == 200
    assert unknown.json()["message"] == request.json()["message"]


def test_authenticated_password_change_revokes_refresh_sessions():
    import uuid
    email = f"password-change-{uuid.uuid4().hex[:10]}@example.com"
    password = "InitialStrongPassphrase!2026"
    registered = client.post("/api/v1/auth/register", json={"email": email, "password": password})
    assert registered.status_code == 201
    logged_in = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert logged_in.status_code == 200
    old_refresh = logged_in.cookies.get("noktasiz_refresh")
    headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}

    wrong = client.post("/api/v1/auth/password/change", headers=headers, json={
        "current_password": "WrongPassword!2026",
        "new_password": "ReplacementStrongPassphrase!2026",
    })
    assert wrong.status_code == 400

    changed = client.post("/api/v1/auth/password/change", headers=headers, json={
        "current_password": password,
        "new_password": "ReplacementStrongPassphrase!2026",
    })
    assert changed.status_code == 200
    assert "tüm oturumlar kapatıldı" in changed.json()["message"]

    assert client.post("/api/v1/auth/login", json={"email": email, "password": password}).status_code == 401
    assert client.post("/api/v1/auth/login", json={
        "email": email, "password": "ReplacementStrongPassphrase!2026"
    }).status_code == 200
    if old_refresh:
        assert client.post("/api/v1/auth/refresh", cookies={"noktasiz_refresh": old_refresh}).status_code == 401


def test_account_export_is_authenticated_and_excludes_credentials():
    import uuid
    email = f"account-export-{uuid.uuid4().hex[:10]}@example.com"
    password = "ExportStrongPassphrase!2026"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": password}).status_code == 201
    logged_in = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert logged_in.status_code == 200
    headers = {"Authorization": f"Bearer {logged_in.json()['access_token']}"}

    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Export Artist"})
    assert artist.status_code == 201

    unauthorized = client.get("/api/v1/account/export")
    assert unauthorized.status_code == 401
    exported = client.get("/api/v1/account/export", headers=headers)
    assert exported.status_code == 200
    assert "attachment;" in exported.headers.get("content-disposition", "")
    data = exported.json()
    assert data["account"]["email"] == email
    assert data["artists"][0]["stage_name"] == "Export Artist"
    assert "password_hash" not in data["account"]
    assert "sessions" not in data
    assert "email action tokens" in data["excluded"]
