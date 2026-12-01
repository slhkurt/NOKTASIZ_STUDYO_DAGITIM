import io
import wave
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def register_and_song(email: str):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Test Artist"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Upload Test"})
    return headers, song.json()["id"]

def wav_bytes():
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(b"\x00\x00\x00\x00" * 4410)
    return stream.getvalue()

def png_bytes():
    stream = io.BytesIO()
    Image.new("RGB", (3000, 3000), "black").save(stream, format="PNG")
    return stream.getvalue()

def test_upload_audio_and_cover_are_attached_to_owned_song():
    headers, song_id = register_and_song("media-owner@example.com")
    audio = client.post("/api/v1/uploads/audio", headers=headers, data={"song_id": song_id}, files={"file": ("master.wav", wav_bytes(), "audio/wav")})
    assert audio.status_code == 201, audio.text
    assert audio.json()["sample_rate"] == 44100
    assert audio.json()["channels"] == 2
    cover = client.post("/api/v1/uploads/cover", headers=headers, data={"song_id": song_id}, files={"file": ("cover.png", png_bytes(), "image/png")})
    assert cover.status_code == 201, cover.text
    assert cover.json()["width"] == 3000
    assert cover.json()["format"] == "JPEG"

def test_upload_rejects_fake_audio_and_foreign_song():
    headers, song_id = register_and_song("media-owner-2@example.com")
    fake = client.post("/api/v1/uploads/audio", headers=headers, data={"song_id": song_id}, files={"file": ("fake.wav", b"not really a wav", "audio/wav")})
    assert fake.status_code == 415
    other_headers, _ = register_and_song("media-other@example.com")
    forbidden = client.post("/api/v1/uploads/audio", headers=other_headers, data={"song_id": song_id}, files={"file": ("master.wav", wav_bytes(), "audio/wav")})
    assert forbidden.status_code == 404


def test_artist_profile_image_is_normalized_private_and_owner_scoped():
    import uuid
    email = f"artist-image-{uuid.uuid4().hex[:10]}@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "ImageStrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "ImageStrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Image Artist"})
    artist_id = artist.json()["id"]

    stream = io.BytesIO()
    Image.new("RGB", (400, 300), "purple").save(stream, format="PNG")
    uploaded = client.post(
        f"/api/v1/uploads/artists/{artist_id}/image",
        headers=headers,
        files={"file": ("avatar.png", stream.getvalue(), "image/png")},
    )
    assert uploaded.status_code == 201, uploaded.text
    assert uploaded.json()["width"] == 512
    assert uploaded.json()["format"] == "JPEG"

    refreshed = client.get(f"/api/v1/artists/{artist_id}", headers=headers)
    assert refreshed.status_code == 200
    assert refreshed.json()["image_url"] == f"/api/v1/uploads/artists/{artist_id}/image"
    image_response = client.get(f"/api/v1/uploads/artists/{artist_id}/image", headers=headers)
    assert image_response.status_code == 200
    assert image_response.headers["content-type"] == "image/jpeg"

    other_email = f"artist-image-other-{uuid.uuid4().hex[:10]}@example.com"
    assert client.post("/api/v1/auth/register", json={"email": other_email, "password": "ImageStrongPassphrase!2026"}).status_code == 201
    other_login = client.post("/api/v1/auth/login", json={"email": other_email, "password": "ImageStrongPassphrase!2026"})
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    assert client.get(f"/api/v1/uploads/artists/{artist_id}/image", headers=other_headers).status_code == 404
    assert client.delete(f"/api/v1/uploads/artists/{artist_id}/image", headers=headers).status_code == 204
    assert client.get(f"/api/v1/uploads/artists/{artist_id}/image", headers=headers).status_code == 404
