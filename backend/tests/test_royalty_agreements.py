from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_royalty_agreement_versions_preserve_each_split_change():
    email = "agreement-history-owner@example.com"
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Agreement Artist"}).json()
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist["id"], "title": "Agreement Track"}).json()

    split = client.post(f"/api/v1/songs/{song['id']}/royalty-splits", headers=headers, json={
        "beneficiary_name": "Producer One", "role": "producer", "share_bps": 3000,
    })
    assert split.status_code == 201, split.text
    first = client.get(f"/api/v1/songs/{song['id']}/royalty-agreements/versions", headers=headers)
    assert first.status_code == 200
    assert len(first.json()) == 1
    assert first.json()[0]["version_number"] == 1
    assert first.json()[0]["snapshot"]["allocated_share_bps"] == 3000

    deleted = client.delete(f"/api/v1/songs/{song['id']}/royalty-splits/{split.json()['id']}", headers=headers)
    assert deleted.status_code == 204
    history = client.get(f"/api/v1/songs/{song['id']}/royalty-agreements/versions", headers=headers)
    assert [item["version_number"] for item in history.json()] == [2, 1]
    assert history.json()[0]["snapshot"]["allocated_share_bps"] == 0
    assert history.json()[1]["snapshot"]["splits"][0]["beneficiary_name"] == "Producer One"
