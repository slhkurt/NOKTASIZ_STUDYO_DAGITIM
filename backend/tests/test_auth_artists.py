from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_register_login_and_artist_ownership():
    email = "artist-test@example.com"
    registered = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"})
    assert registered.status_code == 201

    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ", "genre": "Rap"})
    assert created.status_code == 201
    artist_id = created.json()["id"]

    listed = client.get("/api/v1/artists", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    other = client.post("/api/v1/auth/register", json={"email": "other-user@example.com", "password": "AnotherStrong!2026"})
    assert other.status_code == 201
    other_login = client.post("/api/v1/auth/login", json={"email": "other-user@example.com", "password": "AnotherStrong!2026"})
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    forbidden = client.get(f"/api/v1/artists/{artist_id}", headers=other_headers)
    assert forbidden.status_code == 404

def test_unauthenticated_artist_access_is_denied():
    response = client.get("/api/v1/artists")
    assert response.status_code == 401
