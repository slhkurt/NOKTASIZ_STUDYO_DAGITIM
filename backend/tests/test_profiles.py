from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def register_user(email):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}

def test_artist_platform_profile_and_manual_verification():
    headers = register_user("profile-owner@example.com")
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    profile = client.post("/api/v1/profiles", headers=headers, json={"artist_id": artist.json()["id"], "platform_code": "spotify", "profile_url": "https://open.spotify.com/artist/1234567890", "platform_artist_id": "1234567890"})
    assert profile.status_code == 201, profile.text
    assert profile.json()["verification_status"] == "unverified"
    invalid = client.post("/api/v1/profiles", headers=headers, json={"artist_id": artist.json()["id"], "platform_code": "spotify", "profile_url": "https://youtube.com/@noktasiz"})
    assert invalid.status_code == 422
    duplicate = client.post("/api/v1/profiles", headers=headers, json={"artist_id": artist.json()["id"], "platform_code": "spotify", "profile_url": "https://open.spotify.com/artist/1234567890"})
    assert duplicate.status_code == 409
    verification = client.post(f"/api/v1/profiles/{profile.json()['id']}/verification", headers=headers, json={"official_process_reference": "https://artists.spotify.com/"})
    assert verification.status_code == 201
    assert verification.json()["verification"]["status"] == "manual_pending"
    assert "otomatik başvuru yapılmadı" in verification.json()["message"]
    records = client.get(f"/api/v1/profiles/{profile.json()['id']}/verifications", headers=headers)
    assert records.status_code == 200
    assert len(records.json()) == 1

def test_artist_platform_profile_is_user_scoped():
    owner_headers = register_user("profile-owner-2@example.com")
    artist = client.post("/api/v1/artists", headers=owner_headers, json={"stage_name": "Artist"})
    profile = client.post("/api/v1/profiles", headers=owner_headers, json={"artist_id": artist.json()["id"], "platform_code": "tiktok", "profile_url": "https://www.tiktok.com/@artist"})
    assert profile.status_code == 201
    other_headers = register_user("profile-other@example.com")
    assert client.get("/api/v1/profiles", headers=other_headers).json() == []
    assert client.patch(f"/api/v1/profiles/{profile.json()['id']}", headers=other_headers, json={"profile_url": "https://www.tiktok.com/@other"}).status_code == 404


def test_artist_platform_profile_can_be_updated_and_deleted_by_owner():
    headers = register_user("profile-edit-owner@example.com")
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Artist"})
    profile = client.post("/api/v1/profiles", headers=headers, json={"artist_id": artist.json()["id"], "platform_code": "spotify", "profile_url": "https://open.spotify.com/artist/1234567890"})
    profile_id = profile.json()["id"]
    updated = client.patch(f"/api/v1/profiles/{profile_id}", headers=headers, json={"profile_url": "https://open.spotify.com/artist/abcdefghij"})
    assert updated.status_code == 200, updated.text
    assert updated.json()["profile_url"] == "https://open.spotify.com/artist/abcdefghij"\n    assert updated.json()["verification_status"] == "unverified"
    assert client.delete(f"/api/v1/profiles/{profile_id}", headers=headers).status_code == 204
    assert client.get("/api/v1/profiles", headers=headers).json() == []

def test_artist_platform_profile_cannot_be_deleted_by_another_user():
    owner = register_user("profile-delete-owner@example.com")
    artist = client.post("/api/v1/artists", headers=owner, json={"stage_name": "Artist"})
    profile = client.post("/api/v1/profiles", headers=owner, json={"artist_id": artist.json()["id"], "platform_code": "youtube_music", "profile_url": "https://youtube.com/@artist"})
    outsider = register_user("profile-delete-outsider@example.com")
    assert client.delete(f"/api/v1/profiles/{profile.json()['id']}", headers=outsider).status_code == 404
