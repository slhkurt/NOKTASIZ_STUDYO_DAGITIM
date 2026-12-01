import io
import wave
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def wav_bytes():
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(44100)
        wav.writeframes(b"\x00\x00\x00\x00" * 4410)
    return stream.getvalue()

def cover_bytes():
    stream = io.BytesIO()
    Image.new("RGB", (3000, 3000), "black").save(stream, format="PNG")
    return stream.getvalue()

def test_distribution_request_is_internal_only_and_idempotent():
    email = "distribution-owner@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    artist_id = artist.json()["id"]
    song_payload = {
        "artist_id": artist_id, "title": "Release Test", "genre": "Rap", "language": "tr",
        "release_date": "2026-12-10", "composer": "NOKTASIZ", "lyricist": "NOKTASIZ",
        "producer": "NOKTASIZ", "label": "NOKTASIZ", "copyright_owner": "NOKTASIZ",
        "phonogram_copyright": "NOKTASIZ", "copyright_notice": "NOKTASIZ"
    }
    song = client.post("/api/v1/songs", headers=headers, json=song_payload)
    assert song.status_code == 201, song.text
    song_id = song.json()["id"]
    audio = client.post("/api/v1/uploads/audio", headers=headers, data={"song_id": song_id}, files={"file": ("master.wav", wav_bytes(), "audio/wav")})
    assert audio.status_code == 201, audio.text
    cover = client.post("/api/v1/uploads/cover", headers=headers, data={"song_id": song_id}, files={"file": ("cover.png", cover_bytes(), "image/png")})
    assert cover.status_code == 201, cover.text
    rights = client.post(f"/api/v1/songs/{song_id}/rights", headers=headers, json={
        "owner_confirmation": True, "distribution_permission": True, "samples_cleared": True,
        "beats_licensed": True, "contract_version": "draft-0.1"
    })
    assert rights.status_code == 201, rights.text

    readiness = client.get(f"/api/v1/distribution/songs/{song_id}/readiness", headers=headers)
    assert readiness.status_code == 200, readiness.text
    assert readiness.json()["ready"] is True
    assert readiness.json()["assets"]["audio"]["sha256"]

    platforms = client.get("/api/v1/distribution/platforms", headers=headers)
    assert platforms.status_code == 200
    assert {p["code"] for p in platforms.json()} >= {"spotify", "apple_music", "youtube_music", "tiktok", "meta"}
    payload = {"artist_id": artist_id, "song_id": song_id, "platform_codes": ["spotify", "youtube_music"], "idempotency_key": "release-test-2026-01"}
    submitted = client.post("/api/v1/distribution/requests", headers=headers, json=payload)
    assert submitted.status_code == 201, submitted.text
    body = submitted.json()
    package = client.get(f"/api/v1/distribution/requests/{body['id']}/package", headers=headers)
    assert package.status_code == 200, package.text
    manifest = package.json()
    assert manifest["external_delivery"] is False
    assert manifest["ddex"]["message_generated"] is False
    assert manifest["ddex"]["target_standard"] == "ERN 4.3.2"
    assert manifest["assets"]["audio"]["sha256"]
    assert body["mode"] == "internal_review"
    assert body["is_demo"] is False
    assert all(item["status"] == "pending_review" for item in body["items"])
    assert all(item["external_release_id"] is None and item["platform_url"] is None for item in body["items"])
    schema_status = client.get("/api/v1/distribution/ddex/schema-status", headers=headers)
    assert schema_status.status_code == 200
    assert schema_status.json()["standard"] == "DDEX ERN"
    assert schema_status.json()["external_delivery_enabled"] is False
    jobs = client.get(f"/api/v1/distribution/requests/{body['id']}/jobs", headers=headers)
    assert jobs.status_code == 200
    assert all(job["status"] == "queued_for_preflight" for job in jobs.json())
    assert all(job["external_delivery_enabled"] is False for job in jobs.json())
    assert all("teslim edilmedi" in item["message"] for item in body["items"])

    repeated = client.post("/api/v1/distribution/requests", headers=headers, json=payload)
    assert repeated.status_code == 201, repeated.text
    assert repeated.json()["id"] == body["id"]
    listed = client.get("/api/v1/distribution/requests", headers=headers)
    assert len(listed.json()) == 1
    events = client.get("/api/v1/distribution/requests/" + str(body["id"]) + "/events", headers=headers)
    assert events.status_code == 200
    assert any(event["details"].get("external_submission") is False for event in events.json())
    cancelled = client.post(f"/api/v1/distribution/requests/{body['id']}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

def test_distribution_rejects_missing_metadata_and_foreign_access():
    email = "distribution-incomplete@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Artist"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Incomplete"})
    response = client.post("/api/v1/distribution/requests", headers=headers, json={"artist_id": artist.json()["id"], "song_id": song.json()["id"], "platform_codes": ["spotify"], "idempotency_key": "incomplete-0001"})
    assert response.status_code == 422
    assert "missing_fields" in response.json()["detail"]


def test_routenote_package_contains_uploadable_flac_artwork_and_metadata():
    from io import BytesIO
    from zipfile import ZipFile
    import json

    email = "routenote-package-owner@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    artist_id = artist.json()["id"]
    song_payload = {
        "artist_id": artist_id, "title": "RouteNote Package Test", "genre": "Rap", "language": "tr",
        "release_date": "2026-12-20", "composer": "NOKTASIZ", "lyricist": "NOKTASIZ",
        "producer": "NOKTASIZ", "label": "NOKTASIZ", "copyright_owner": "NOKTASIZ",
        "phonogram_copyright": "NOKTASIZ", "copyright_notice": "NOKTASIZ"
    }
    song = client.post("/api/v1/songs", headers=headers, json=song_payload)
    assert song.status_code == 201, song.text
    song_id = song.json()["id"]
    audio = client.post("/api/v1/uploads/audio", headers=headers, data={"song_id": song_id},
        files={"file": ("master.wav", wav_bytes(), "audio/wav")})
    assert audio.status_code == 201, audio.text
    cover = client.post("/api/v1/uploads/cover", headers=headers, data={"song_id": song_id},
        files={"file": ("cover.png", cover_bytes(), "image/png")})
    assert cover.status_code == 201, cover.text
    rights = client.post(f"/api/v1/songs/{song_id}/rights", headers=headers, json={
        "owner_confirmation": True, "distribution_permission": True, "samples_cleared": True,
        "beats_licensed": True, "contract_version": "personal-release-1.0"
    })
    assert rights.status_code == 201, rights.text

    response = client.get(f"/api/v1/distribution/songs/{song_id}/routenote-package", headers=headers)
    assert response.status_code == 200, response.text
    assert response.headers["x-noktasiz-external-delivery"] == "false"
    with ZipFile(BytesIO(response.content)) as archive:
        names = archive.namelist()
        audio_name = next(name for name in names if name.endswith("/audio.flac"))
        cover_name = next(name for name in names if name.endswith("/cover.jpg"))
        metadata_name = next(name for name in names if name.endswith("/metadata.json"))
        assert archive.read(audio_name).startswith(b"fLaC")
        assert archive.read(cover_name).startswith(b"\\xff\\xd8")
        metadata = json.loads(archive.read(metadata_name))
        assert metadata["submission_status"] == "not_submitted"
        assert metadata["track"]["sample_rate"] == 44100
        assert metadata["track"]["channels"] == 2
        assert any(name.endswith("/UPLOAD_INSTRUCTIONS.txt") for name in names)
