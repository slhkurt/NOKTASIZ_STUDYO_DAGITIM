from urllib.parse import parse_qs, urlparse

from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.user import User

client = TestClient(app)


def register_and_login(email, verified=False):
    registered = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"})
    assert registered.status_code == 201, registered.text
    if verified:
        with SessionLocal() as db:
            user = db.query(User).filter(User.email == email).one()
            user.is_verified = True
            db.commit()
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_collaborator_invitation_requires_verified_matching_account_and_explicit_consent():
    owner_headers = register_and_login("royalty-invite-owner@example.com")
    artist = client.post("/api/v1/artists", headers=owner_headers, json={"stage_name": "Invite Owner"})
    song = client.post("/api/v1/songs", headers=owner_headers, json={"artist_id": artist.json()["id"], "title": "Consent Track"})
    song_id = song.json()["id"]

    invited_headers = register_and_login("royalty-invite-collaborator@example.com")
    with SessionLocal() as db:
        invited_user = db.query(User).filter(User.email == "royalty-invite-collaborator@example.com").one()
        invited_user.is_verified = True
        db.commit()

    invitation = client.post(
        f"/api/v1/royalty-invitations/songs/{song_id}/royalty-invitations",
        headers=owner_headers,
        json={
            "invited_email": "royalty-invite-collaborator@example.com",
            "beneficiary_name": "Collaborator One",
            "role": "producer",
            "share_bps": 4000,
        },
    )
    assert invitation.status_code == 201, invitation.text
    body = invitation.json()
    assert body["status"] == "pending"
    assert body["share_bps"] == 4000
    assert "email_sent" in body
    token = parse_qs(urlparse(body["invitation_url"]).query)["royalty_invite"][0]

    # A pending invitation reserves its percentage and cannot be double-allocated.
    overflow = client.post(
        f"/api/v1/songs/{song_id}/royalty-splits",
        headers=owner_headers,
        json={"beneficiary_name": "Another Collaborator", "role": "other", "share_bps": 7000},
    )
    assert overflow.status_code == 422

    # A different authenticated account cannot accept the invitation.
    outsider_headers = register_and_login("royalty-invite-outsider@example.com")
    denied = client.post(
        "/api/v1/royalty-invitations/respond",
        headers=outsider_headers,
        json={"token": token, "decision": "accept"},
    )
    assert denied.status_code == 403

    accepted = client.post(
        "/api/v1/royalty-invitations/respond",
        headers=invited_headers,
        json={"token": token, "decision": "accept"},
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["invitation"]["status"] == "accepted"

    splits = client.get(f"/api/v1/songs/{song_id}/royalty-splits", headers=owner_headers)
    assert splits.status_code == 200
    assert len(splits.json()) == 1
    assert splits.json()[0]["beneficiary_name"] == "Collaborator One"
    assert splits.json()[0]["share_bps"] == 4000

    reused = client.post(
        "/api/v1/royalty-invitations/respond",
        headers=invited_headers,
        json={"token": token, "decision": "accept"},
    )
    assert reused.status_code == 409

    history = client.get(
        f"/api/v1/royalty-invitations/songs/{song_id}/royalty-invitations",
        headers=owner_headers,
    )
    assert history.status_code == 200
    assert history.json()[0]["status"] == "accepted"


def test_unverified_user_cannot_accept_royalty_invitation():
    owner_headers = register_and_login("royalty-unverified-owner@example.com")
    artist = client.post("/api/v1/artists", headers=owner_headers, json={"stage_name": "Unverified Owner"})
    song = client.post("/api/v1/songs", headers=owner_headers, json={"artist_id": artist.json()["id"], "title": "Unverified Track"})
    collaborator_headers = register_and_login("royalty-unverified-collab@example.com")
    invite = client.post(
        f"/api/v1/royalty-invitations/songs/{song.json()['id']}/royalty-invitations",
        headers=owner_headers,
        json={"invited_email": "royalty-unverified-collab@example.com", "beneficiary_name": "Unverified", "role": "performer", "share_bps": 1000},
    )
    assert invite.status_code == 201, invite.text
    token = parse_qs(urlparse(invite.json()["invitation_url"]).query)["royalty_invite"][0]
    response = client.post(
        "/api/v1/royalty-invitations/respond",
        headers=collaborator_headers,
        json={"token": token, "decision": "accept"},
    )
    assert response.status_code == 403
