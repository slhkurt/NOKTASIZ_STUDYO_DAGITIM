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


def test_email_change_requires_new_address_confirmation_and_revokes_sessions(monkeypatch):
    import uuid
    outbox = []
    monkeypatch.setattr(
        "app.api.v1.routes.auth.send_email",
        lambda recipient, subject, body: outbox.append({"recipient": recipient, "subject": subject, "body": body}) or True,
    )
    monkeypatch.setattr(settings, "app_env", "development")
    suffix = uuid.uuid4().hex[:10]
    old_email = f"email-old-{suffix}@example.com"
    new_email = f"email-new-{suffix}@example.com"
    password = "EmailChangeStrongPassphrase!2026"
    assert client.post("/api/v1/auth/register", json={"email": old_email, "password": password}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": old_email, "password": password})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    old_refresh = login.cookies.get("noktasiz_refresh")

    wrong = client.post("/api/v1/auth/email/change/request", headers=headers, json={"new_email": new_email, "current_password": "WrongPassword!2026"})
    assert wrong.status_code == 400
    requested = client.post("/api/v1/auth/email/change/request", headers=headers, json={"new_email": new_email, "current_password": password})
    assert requested.status_code == 200
    assert outbox[-1]["recipient"] == new_email
    assert outbox[-1]["subject"].startswith("NOKTASIZ STÜDYO yeni e-posta")
    assert client.post("/api/v1/auth/login", json={"email": old_email, "password": password}).status_code == 200

    token = _token_from_message(outbox)
    confirmed = client.post("/api/v1/auth/email/change/confirm", json={"token": token})
    assert confirmed.status_code == 200
    assert confirmed.json()["email"] == new_email
    assert client.post("/api/v1/auth/email/change/confirm", json={"token": token}).status_code == 400
    assert client.post("/api/v1/auth/login", json={"email": old_email, "password": password}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": new_email, "password": password}).status_code == 200
    if old_refresh:
        assert client.post("/api/v1/auth/refresh", cookies={"noktasiz_refresh": old_refresh}).status_code == 401


def test_account_deletion_is_a_cancellable_request_not_immediate_erasure():
    import uuid
    email = f"deletion-{uuid.uuid4().hex[:10]}@example.com"
    password = "DeletionStrongPassphrase!2026"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": password}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    bad_confirmation = client.post("/api/v1/account/deletion-request", headers=headers, json={
        "current_password": password, "confirmation": "DELETE", "reason": "test"
    })
    assert bad_confirmation.status_code == 400
    wrong_password = client.post("/api/v1/account/deletion-request", headers=headers, json={
        "current_password": "WrongPassword!2026", "confirmation": "HESABIMI SİL"
    })
    assert wrong_password.status_code == 400

    created = client.post("/api/v1/account/deletion-request", headers=headers, json={
        "current_password": password, "confirmation": "HESABIMI SİL", "reason": "Test talebi"
    })
    assert created.status_code == 201
    assert created.json()["status"] == "pending_review"
    assert "silinmedi" in created.json()["message"]
    duplicate = client.post("/api/v1/account/deletion-request", headers=headers, json={
        "current_password": password, "confirmation": "HESABIMI SİL"
    })
    assert duplicate.status_code == 409
    current = client.get("/api/v1/account/deletion-request", headers=headers)
    assert current.status_code == 200
    assert current.json()["request"]["status"] == "pending_review"
    cancelled = client.post("/api/v1/account/deletion-request/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert client.get("/api/v1/account/deletion-request", headers=headers).json()["request"]["status"] == "cancelled"
    assert client.post("/api/v1/auth/login", json={"email": email, "password": password}).status_code == 200


def test_admin_deletion_review_is_role_gated_audited_and_never_erases_account():
    import uuid
    from sqlalchemy import update
    from app.database.session import SessionLocal
    from app.models.user import User

    suffix = uuid.uuid4().hex[:10]
    user_email = f"review-user-{suffix}@example.com"
    admin_email = f"review-admin-{suffix}@example.com"
    password = "DeletionReviewStrongPassphrase!2026"

    assert client.post("/api/v1/auth/register", json={"email": user_email, "password": password}).status_code == 201
    user_login = client.post("/api/v1/auth/login", json={"email": user_email, "password": password})
    user_headers = {"Authorization": f"Bearer {user_login.json()['access_token']}"}
    created = client.post("/api/v1/account/deletion-request", headers=user_headers, json={
        "current_password": password,
        "confirmation": "HESABIMI SİL",
        "reason": "Kullanıcı hesabını kapatmak istiyor.",
    })
    assert created.status_code == 201
    request_id = created.json()["id"]

    assert client.post("/api/v1/auth/register", json={"email": admin_email, "password": password}).status_code == 201
    admin_login = client.post("/api/v1/auth/login", json={"email": admin_email, "password": password})
    admin_user_id = admin_login.json()["user"]["id"]
    with SessionLocal() as db:
        db.execute(update(User).where(User.id == admin_user_id).values(role="admin"))
        db.commit()

    admin_login = client.post("/api/v1/auth/login", json={"email": admin_email, "password": password})
    admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
    regular_cannot_list = client.get("/api/v1/admin/deletion-requests", headers=user_headers)
    assert regular_cannot_list.status_code == 403

    listing = client.get("/api/v1/admin/deletion-requests?status=pending_review", headers=admin_headers)
    assert listing.status_code == 200
    item = next(row for row in listing.json()["items"] if row["id"] == request_id)
    assert item["email"] == user_email

    reviewed = client.post(f"/api/v1/admin/deletion-requests/{request_id}/review", headers=admin_headers, json={
        "decision": "approve_manual_review",
        "note": "Kimlik ve saklama yükümlülükleri manuel olarak kontrol edilecek.",
    })
    assert reviewed.status_code == 200
    assert reviewed.json()["status"] == "reviewed_approved"
    assert "silmez" in reviewed.json()["message"]

    events = client.get(f"/api/v1/admin/deletion-requests/{request_id}/events", headers=admin_headers)
    assert events.status_code == 200
    assert [event["event_type"] for event in events.json()["events"]] == ["request_created", "review_approved"]
    assert events.json()["events"][-1]["actor_user_id"] == admin_user_id

    current = client.get("/api/v1/account/deletion-request", headers=user_headers)
    assert current.status_code == 200
    assert current.json()["request"]["status"] == "reviewed_approved"
    assert client.post("/api/v1/auth/login", json={"email": user_email, "password": password}).status_code == 200

    repeated = client.post(f"/api/v1/admin/deletion-requests/{request_id}/review", headers=admin_headers, json={
        "decision": "reject",
        "note": "Tekrar inceleme denemesi.",
    })
    assert repeated.status_code == 409
