from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def register(email):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}

def test_template_seo_content_generation_edit_and_ownership():
    headers = register("seo-owner@example.com")
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Camın Ardında", "genre": "Rap"})
    generated = client.post("/api/v1/seo/generate", headers=headers, json={"song_id": song.json()["id"], "language": "tr"})
    assert generated.status_code == 201, generated.text
    body = generated.json()
    assert body["generation_mode"] == "local_template"
    assert len(body["contents"]) == 5
    assert body["youtube_title"].startswith("NOKTASIZ")
    instagram = next(item for item in body["contents"] if item["channel"] == "instagram")
    updated = client.patch(f"/api/v1/seo/contents/{instagram['id']}", headers=headers, json={"body": "Yeni düzenlenmiş tanıtım metni."})
    assert updated.status_code == 200
    plans = client.get("/api/v1/seo/plans", headers=headers, params={"song_id": song.json()["id"]})
    assert plans.status_code == 200
    assert next(item for item in plans.json()[0]["contents"] if item["id"] == instagram["id"])["body"] == "Yeni düzenlenmiş tanıtım metni."
    other = register("seo-other@example.com")
    assert client.get(f"/api/v1/seo/plans/{body['id']}", headers=other).status_code == 404
