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
