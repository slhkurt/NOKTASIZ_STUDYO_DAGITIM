from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_metadata_history_contributors_and_rights_workflow():
    email = "metadata-owner@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "NOKTASIZ"})
    artist_id = artist.json()["id"]
    album = client.post("/api/v1/songs/albums", headers=headers, json={"artist_id": artist_id, "title": "Gece EP", "release_type": "ep", "upc": "123456789012"})
    assert album.status_code == 201, album.text
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist_id, "album_id": album.json()["id"], "title": "Camın Ardında"})
    assert song.status_code == 201, song.text
    song_id = song.json()["id"]
    assert song.json()["album_id"] == album.json()["id"]
    update = client.patch(f"/api/v1/songs/{song_id}", headers=headers, json={"genre": "Rap", "language": "tr", "release_date": "2026-12-01", "composer": "NOKTASIZ", "lyricist": "NOKTASIZ", "producer": "NOKTASIZ", "label": "NOKTASIZ", "copyright_owner": "NOKTASIZ", "phonogram_copyright": "NOKTASIZ", "copyright_notice": "NOKTASIZ"})
    assert update.status_code == 200, update.text
    versions = client.get(f"/api/v1/songs/{song_id}/metadata/versions", headers=headers)
    assert [item["version"] for item in versions.json()] == [2, 1]
    contributor = client.post(f"/api/v1/songs/{song_id}/contributors", headers=headers, json={"name": "NOKTASIZ", "role": "performer"})
    assert contributor.status_code == 201, contributor.text
    contributor_id = contributor.json()["id"]
    contributor_update = client.patch(f"/api/v1/songs/{song_id}/contributors/{contributor_id}", headers=headers, json={"name": "NOKTASIZ Official", "sort_order": 1})
    assert contributor_update.status_code == 200, contributor_update.text
    assert contributor_update.json()["name"] == "NOKTASIZ Official"
    null_update = client.patch(f"/api/v1/songs/{song_id}/contributors/{contributor_id}", headers=headers, json={"name": None})
    assert null_update.status_code == 200
    assert null_update.json()["name"] == "NOKTASIZ Official"
    assert client.get(f"/api/v1/songs/{song_id}/contributors", headers=headers).json()[0]["sort_order"] == 1
    rights = client.post(f"/api/v1/songs/{song_id}/rights", headers=headers, json={"owner_confirmation": True, "distribution_permission": True, "samples_cleared": True, "beats_licensed": True, "contract_version": "draft-0.1"})
    assert rights.status_code == 201, rights.text
    assert rights.json()["contract_version"] == "draft-0.1"
    rights_second = client.post(f"/api/v1/songs/{song_id}/rights", headers=headers, json={"owner_confirmation": True, "distribution_permission": True, "samples_cleared": True, "beats_licensed": True, "contract_version": "draft-0.2"})
    assert rights_second.status_code == 201, rights_second.text
    rights_history = client.get(f"/api/v1/songs/{song_id}/rights/history", headers=headers)
    assert rights_history.status_code == 200
    assert [item["contract_version"] for item in rights_history.json()] == ["draft-0.2", "draft-0.1"]
    contributor_delete = client.delete(f"/api/v1/songs/{song_id}/contributors/{contributor_id}", headers=headers)
    assert contributor_delete.status_code == 204
    assert client.get(f"/api/v1/songs/{song_id}/contributors", headers=headers).json() == []
    validation = client.get(f"/api/v1/songs/{song_id}/metadata/validate", headers=headers)
    assert validation.status_code == 200
    assert validation.json()["checks"]["rights_declaration"] is True
    assert validation.json()["checks"]["audio_file"] is False

def test_rights_acceptance_requires_all_declarations():
    email = "metadata-rights@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Artist"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Test"})
    invalid = client.post(f"/api/v1/songs/{song.json()['id']}/rights", headers=headers, json={"owner_confirmation": True, "distribution_permission": True, "samples_cleared": False, "beats_licensed": True, "contract_version": "draft-0.1"})
    assert invalid.status_code == 422
