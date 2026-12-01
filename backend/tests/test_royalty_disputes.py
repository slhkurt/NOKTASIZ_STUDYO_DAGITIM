from fastapi.testclient import TestClient
from app.main import app
from app.database.session import SessionLocal
from app.models.user import User

client = TestClient(app)


def register_and_login(email, verified=False):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    if verified:
        with SessionLocal() as db:
            db.query(User).filter(User.email == email).one().is_verified = True
            db.commit()
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_royalty_dispute_lifecycle_and_append_only_events():
    owner = register_and_login("dispute-owner@example.com")
    artist = client.post("/api/v1/artists", headers=owner, json={"stage_name": "Dispute Artist"}).json()
    song = client.post("/api/v1/songs", headers=owner, json={"artist_id": artist["id"], "title": "Dispute Song"}).json()
    split = client.post(f"/api/v1/songs/{song['id']}/royalty-splits", headers=owner, json={
        "beneficiary_name": "Producer", "role": "producer", "share_bps": 2500,
    })
    assert split.status_code == 201, split.text
    opened = client.post(f"/api/v1/royalty-disputes/songs/{song['id']}/disputes", headers=owner, json={
        "split_id": split.json()["id"], "subject": "Pay oranı itirazı",
        "description": "Kayıtlı pay oranının üzerinde anlaşmazlık bulunmaktadır.",
    })
    assert opened.status_code == 201, opened.text
    dispute_id = opened.json()["id"]

    outsider = register_and_login("dispute-outsider@example.com")
    assert client.get(f"/api/v1/royalty-disputes/{dispute_id}", headers=outsider).status_code == 404
    assert client.post(f"/api/v1/royalty-disputes/{dispute_id}/resolve", headers=owner, json={
        "resolution": "Tarafların sunduğu bilgiler incelendi ve kayıt açıklığa kavuşturuldu.",
    }).status_code == 200
    detail = client.get(f"/api/v1/royalty-disputes/{dispute_id}", headers=owner)
    assert detail.status_code == 200
    assert [event["event_type"] for event in detail.json()["events"]] == ["opened", "resolved"]
    assert client.post(f"/api/v1/royalty-disputes/{dispute_id}/withdraw", headers=owner).status_code == 409


def test_accepted_collaborator_can_open_dispute_but_cannot_resolve():
    owner = register_and_login("dispute-collab-owner@example.com")
    artist = client.post("/api/v1/artists", headers=owner, json={"stage_name": "Dispute Owner"}).json()
    song = client.post("/api/v1/songs", headers=owner, json={"artist_id": artist["id"], "title": "Collab Dispute"}).json()
    collaborator = register_and_login("dispute-collab@example.com", verified=True)
    invite = client.post(f"/api/v1/royalty-invitations/songs/{song['id']}/royalty-invitations", headers=owner, json={
        "invited_email": "dispute-collab@example.com", "beneficiary_name": "Collab", "role": "producer", "share_bps": 2000,
    }).json()
    from urllib.parse import parse_qs, urlparse
    token = parse_qs(urlparse(invite["invitation_url"]).query)["royalty_invite"][0]
    assert client.post("/api/v1/royalty-invitations/respond", headers=collaborator, json={"token": token, "decision": "accept"}).status_code == 200
    split = client.get(f"/api/v1/songs/{song['id']}/royalty-splits", headers=owner).json()[0]
    opened = client.post(f"/api/v1/royalty-disputes/songs/{song['id']}/disputes", headers=collaborator, json={
        "split_id": split["id"], "subject": "Kredi bilgisi itirazı",
        "description": "Eser kredisi ve gelir paylaşım oranı konusunda inceleme talep ediyorum.",
    })
    assert opened.status_code == 201, opened.text
    dispute_id = opened.json()["id"]
    assert client.post(f"/api/v1/royalty-disputes/{dispute_id}/resolve", headers=collaborator, json={
        "resolution": "Bu kullanıcı bu kaydı sonuçlandıramaz.",
    }).status_code == 403
    response = client.post(f"/api/v1/royalty-disputes/{dispute_id}/respond", headers=owner, json={
        "message": "İtirazınızı aldım, belgeleri inceleyeceğim.",
    })
    assert response.status_code == 200, response.text
    assert client.post(f"/api/v1/royalty-disputes/{dispute_id}/resolve", headers=owner, json={
        "resolution": "Tarafların mutabakatıyla kayıt güncellenecek.",
    }).status_code == 200
