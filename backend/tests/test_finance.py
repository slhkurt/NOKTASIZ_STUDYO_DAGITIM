from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from app.core.config import settings
from app.database.session import SessionLocal
from app.models.user import User
from app.main import app

client = TestClient(app)

def register(email):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}

def user_id(email):
    with SessionLocal() as db:
        return db.query(User).filter(User.email == email).one().id

def make_admin(email):
    headers = register(email)
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == email).one()
        user.role = "super_admin"
        db.commit()
    return headers

def test_royalty_and_payout_flow():
    settings.bank_data_encryption_key = Fernet.generate_key().decode()
    artist_headers = register("royalty-artist@example.com")
    admin_headers = make_admin("royalty-admin@example.com")
    artist = client.post("/api/v1/artists", headers=artist_headers, json={"stage_name": "NOKTASIZ"})
    song = client.post("/api/v1/songs", headers=artist_headers, json={"artist_id": artist.json()["id"], "title": "Royalty Track", "isrc": "TRABC2600001"})
    csv_data = b"ISRC,date,streams,gross_revenue,currency\nTRABC2600001,2026-10-01,1000,100.00,USD\n"
    report = client.post("/api/v1/analytics/imports", headers=artist_headers, data={"platform_code": "spotify"}, files={"file": ("royalties.csv", csv_data, "text/csv")})
    assert report.status_code == 201, report.text
    rule = client.post("/api/v1/admin/commission-rules", headers=admin_headers, json={"rate": "0.10", "effective_from": "2026-01-01"})
    assert rule.status_code == 201, rule.text
    statement = client.post("/api/v1/admin/royalties/statements", headers=admin_headers, json={
        "user_id": user_id("royalty-artist@example.com"), "artist_id": artist.json()["id"],
        "period_start": "2026-10-01", "period_end": "2026-10-31", "currency": "USD",
        "partner_deductions": "10.00", "taxes": "5.00"
    })
    assert statement.status_code == 201, statement.text
    assert statement.json()["gross_revenue"] == "100.000000"
    assert statement.json()["distributable_net"] == "85.000000"
    assert statement.json()["commission_amount"] == "8.500000"
    assert statement.json()["artist_share"] == "76.500000"
    approved = client.post(f"/api/v1/admin/royalties/statements/{statement.json()['id']}/approve", headers=admin_headers)
    assert approved.status_code == 200
    bank = client.post("/api/v1/payouts/bank-accounts", headers=artist_headers, json={"account_holder": "NOKTASIZ", "bank_name": "Test Bank", "iban": "GB82 WEST 1234 5698 7654 32"})
    assert bank.status_code == 201, bank.text
    assert bank.json()["iban_masked"].endswith("5432")
    payout = client.post("/api/v1/payouts/requests", headers=artist_headers, json={"artist_id": artist.json()["id"], "bank_account_id": bank.json()["id"], "amount": "76.50", "currency": "USD"})
    assert payout.status_code == 201, payout.text
    overdraw = client.post("/api/v1/payouts/requests", headers=artist_headers, json={"artist_id": artist.json()["id"], "bank_account_id": bank.json()["id"], "amount": "0.01", "currency": "USD"})
    assert overdraw.status_code == 422
    approved_payout = client.post(f"/api/v1/admin/payouts/requests/{payout.json()['id']}/approve", headers=admin_headers)
    assert approved_payout.status_code == 200
    paid = client.post(f"/api/v1/admin/payouts/requests/{payout.json()['id']}/mark-paid", headers=admin_headers, json={"external_reference": "MANUAL-TRANSFER-001"})
    assert paid.status_code == 200
    assert "gerçekleştirilmedi" in paid.json()["message"]
    balance = client.get("/api/v1/payouts/balance", headers=artist_headers, params={"artist_id": artist.json()["id"], "currency": "USD"})
    assert balance.json()["available_balance"] == "0.000000"

def test_non_admin_cannot_change_commission_rules():
    headers = register("royalty-regular@example.com")
    response = client.post("/api/v1/admin/commission-rules", headers=headers, json={"rate": "0.15", "effective_from": "2026-01-01"})
    assert response.status_code == 403
