from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def register(email):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}

def test_smart_link_public_landing_qr_and_click_tracking():
    headers = register("smart-link-owner@example.com")
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Camın Ardında"})
    created = client.post("/api/v1/smart-links", headers=headers, json={"song_id": song.json()["id"], "slug": "camin-ardinda", "destinations": {"spotify": "https://open.spotify.com/track/1234567890", "youtube_music": "https://music.youtube.com/watch?v=abc"}})
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["click_count"] == 0
    assert len(body["destinations"]) == 2
    public = client.get("/api/v1/smart-links/public/" + body["slug"])
    assert public.status_code == 200
    assert public.json()["song_title"] == "Camın Ardında"
    qr = client.get("/api/v1/smart-links/public/" + body["slug"] + "/qr")
    assert qr.status_code == 200
    assert qr.headers["content-type"] == "image/png"
    click = client.get("/api/v1/smart-links/public/" + body["slug"] + "/go/spotify", follow_redirects=False)
    assert click.status_code == 302
    assert click.headers["location"] == "https://open.spotify.com/track/1234567890"
    refreshed = client.get("/api/v1/smart-links/" + str(body["id"]), headers=headers)
    assert refreshed.json()["click_count"] == 1

def test_smart_link_rejects_wrong_domain_and_protects_ownership():
    headers = register("smart-link-owner-2@example.com")
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Artist"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Track"})
    invalid = client.post("/api/v1/smart-links", headers=headers, json={"song_id": song.json()["id"], "destinations": {"spotify": "https://youtube.com/@artist"}})
    assert invalid.status_code == 422
    created = client.post("/api/v1/smart-links", headers=headers, json={"song_id": song.json()["id"], "destinations": {"tiktok": "https://www.tiktok.com/@artist"}})
    assert created.status_code == 201
    other = register("smart-link-other@example.com")
    assert client.get("/api/v1/smart-links/" + str(created.json()["id"]), headers=other).status_code == 404
