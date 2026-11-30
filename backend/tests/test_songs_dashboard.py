from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_song_catalog_and_dashboard_are_user_scoped():
    email = "catalog-owner@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    artist_id = artist.json()["id"]
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist_id, "title": "Camın Ardında"})
    assert song.status_code == 201
    assert song.json()["status"] == "draft"
    dashboard = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dashboard.json()["songs"]["total"] == 1
    assert dashboard.json()["streaming"]["available"] is False

    other = client.post("/api/v1/auth/register", json={"email": "catalog-other@example.com", "password": "AnotherStrong!2026"})
    assert other.status_code == 201
    other_login = client.post("/api/v1/auth/login", json={"email": "catalog-other@example.com", "password": "AnotherStrong!2026"})
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    assert client.get(f"/api/v1/songs/{song.json()['id']}", headers=other_headers).status_code == 404
