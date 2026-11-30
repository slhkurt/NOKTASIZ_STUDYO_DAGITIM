import io
from openpyxl import Workbook
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def create_song_for_report(email, isrc):
    assert client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPassphrase!2026"}).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPassphrase!2026"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    artist = client.post("/api/v1/artists", headers=headers, json={"stage_name": "Report Artist"})
    song = client.post("/api/v1/songs", headers=headers, json={"artist_id": artist.json()["id"], "title": "Report Track", "isrc": isrc})
    assert song.status_code == 201, song.text
    return headers, song.json()["id"]

def test_csv_report_import_and_analytics_aggregation():
    headers, song_id = create_song_for_report("analytics-csv@example.com", "TRABC2600001")
    csv_data = (
        "ISRC,date,streams,gross_revenue,currency\n"
        "TRABC2600001,2026-10-01,125,1.234500,USD\n"
        "TRABC2600001,2026-10-01,25,0.500000,USD\n"
    ).encode()
    imported = client.post("/api/v1/analytics/imports", headers=headers, data={"platform_code": "spotify"}, files={"file": ("spotify-report.csv", csv_data, "text/csv")})
    assert imported.status_code == 201, imported.text
    assert imported.json()["status"] == "completed"
    assert imported.json()["rows_total"] == 2
    assert imported.json()["rows_imported"] == 2
    overview = client.get("/api/v1/analytics/overview", headers=headers)
    assert overview.status_code == 200
    assert overview.json()["streams_by_platform"][0]["streams"] == 150
    revenue = overview.json()["gross_revenue_by_platform_currency"][0]
    assert revenue["currency"] == "USD"
    assert revenue["gross_revenue"] == "1.734500"
    duplicate = client.post("/api/v1/analytics/imports", headers=headers, data={"platform_code": "spotify"}, files={"file": ("spotify-report.csv", csv_data, "text/csv")})
    assert duplicate.status_code == 409
    overlapping_csv = (
        "ISRC,date,streams,gross_revenue,currency\n"
        "TRABC2600001,2026-10-01,10,0.100000,USD\n"
    ).encode()
    overlapping = client.post("/api/v1/analytics/imports", headers=headers, data={"platform_code": "spotify"}, files={"file": ("overlap.csv", overlapping_csv, "text/csv")})
    assert overlapping.status_code == 409
    invalid_range = client.get("/api/v1/analytics/overview?start_date=2026-11-01&end_date=2026-10-01", headers=headers)
    assert invalid_range.status_code == 422
    detail = client.get(f"/api/v1/analytics/songs/{song_id}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["daily_streams"]) == 1
    invalid_song_range = client.get(f"/api/v1/analytics/songs/{song_id}?start_date=2026-11-01&end_date=2026-10-01", headers=headers)
    assert invalid_song_range.status_code == 422
    dashboard = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["streaming"]["total_streams"] == 150
    assert dashboard.json()["royalties"]["gross_reported_by_currency"][0]["currency"] == "USD"

def test_xlsx_import_and_unmatched_isrc_partial_status():
    headers, _song_id = create_song_for_report("analytics-xlsx@example.com", "TRXYZ2600002")
    stream = io.BytesIO()
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["ISRC", "date", "streams", "gross_revenue", "currency"])
    sheet.append(["TRXYZ2600002", "2026-10-02", 40, 0.75, "EUR"])
    sheet.append(["TRMISS2600003", "2026-10-02", 20, 0.25, "EUR"])
    workbook.save(stream)
    imported = client.post("/api/v1/analytics/imports", headers=headers, data={"platform_code": "apple_music"}, files={"file": ("apple-report.xlsx", stream.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert imported.status_code == 201, imported.text
    assert imported.json()["status"] == "partial"
    assert imported.json()["rows_total"] == 2
    assert imported.json()["rows_imported"] == 1
    assert imported.json()["errors"]

def test_royalty_calculation_is_currency_scoped_idempotent_and_private():
    headers, _song_id = create_song_for_report("royalty-owner@example.com", "TRROY2600001")
    csv_data = """ISRC,date,streams,gross_revenue,currency
TRROY2600001,2026-09-01,500,10.000000,USD
TRROY2600001,2026-09-01,100,2.000000,EUR
""".encode()
    imported = client.post(
        "/api/v1/analytics/imports",
        headers=headers,
        data={"platform_code": "spotify"},
        files={"file": ("royalty-report.csv", csv_data, "text/csv")},
    )
    assert imported.status_code == 201, imported.text

    # Split shares are percentages of the artist share after platform commission.
    split_a = client.post(f"/api/v1/songs/{_song_id}/royalty-splits", headers=headers, json={"beneficiary_name": "Producer One", "role": "producer", "share_bps": 2500})
    assert split_a.status_code == 201, split_a.text
    split_b = client.post(f"/api/v1/songs/{_song_id}/royalty-splits", headers=headers, json={"beneficiary_name": "Writer One", "role": "lyricist", "share_bps": 1000})
    assert split_b.status_code == 201, split_b.text
    overflow = client.post(f"/api/v1/songs/{_song_id}/royalty-splits", headers=headers, json={"beneficiary_name": "Over Limit", "role": "other", "share_bps": 7000})
    assert overflow.status_code == 422
    splits = client.get(f"/api/v1/songs/{_song_id}/royalty-splits", headers=headers)
    assert sum(row["share_bps"] for row in splits.json()) == 3500

    reports = client.get("/api/v1/analytics/reports", headers=headers)
    assert reports.status_code == 200
    report_id = reports.json()[0]["id"]
    calculation = client.post(f"/api/v1/analytics/reports/{report_id}/calculate-royalties", headers=headers)
    assert calculation.status_code == 200, calculation.text
    result = calculation.json()
    assert result["status"] == "estimate"
    assert result["commission_rate_bps"] == 1500
    totals = {row["currency"]: row for row in result["totals_by_currency"]}
    assert totals["USD"]["gross_revenue"] == "10.000000"
    assert totals["USD"]["commission_amount"] == "1.500000"
    assert totals["USD"]["artist_share_amount"] == "8.500000"
    assert totals["EUR"]["gross_revenue"] == "2.000000"
    assert totals["EUR"]["commission_amount"] == "0.300000"
    assert totals["EUR"]["artist_share_amount"] == "1.700000"
    usd_item = next(item for item in result["items"] if item["currency"] == "USD")
    assert usd_item["splits"][0]["amount"] == "2.125000"
    assert usd_item["splits"][1]["amount"] == "0.850000"
    assert usd_item["catalog_owner_amount"] == "5.525000"
    # A later agreement change must not rewrite an existing calculation snapshot.
    removed = client.delete(f"/api/v1/songs/{_song_id}/royalty-splits/{split_a.json()['id']}", headers=headers)
    assert removed.status_code == 204

    repeated = client.post(f"/api/v1/analytics/reports/{report_id}/calculate-royalties", headers=headers)
    assert repeated.status_code == 200
    assert repeated.json()["id"] == result["id"]
    repeated_usd = next(item for item in repeated.json()["items"] if item["currency"] == "USD")
    assert repeated_usd["splits"][0]["beneficiary_name"] == "Producer One"
    assert repeated_usd["catalog_owner_amount"] == "5.525000"
    statement = client.get(f"/api/v1/analytics/royalties/{result['id']}/statement.csv", headers=headers)
    assert statement.status_code == 200
    assert "text/csv" in statement.headers["content-type"]
    assert "Producer One" in statement.text
    assert "Writer One" in statement.text
    assert "Katalog sahibi bakiyesi" in statement.text
    assert "TAHMİNİ - ÖDEME BELGESİ DEĞİLDİR" in statement.text
    history = client.get("/api/v1/analytics/royalties", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 1

    assert client.post("/api/v1/auth/register", json={"email": "royalty-outsider@example.com", "password": "StrongPassphrase!2026"}).status_code == 201
    outsider_login = client.post("/api/v1/auth/login", json={"email": "royalty-outsider@example.com", "password": "StrongPassphrase!2026"})
    outsider_headers = {"Authorization": f"Bearer {outsider_login.json()['access_token']}"}
    denied = client.post(f"/api/v1/analytics/reports/{report_id}/calculate-royalties", headers=outsider_headers)
    assert denied.status_code == 404
    denied_splits = client.get(f"/api/v1/songs/{_song_id}/royalty-splits", headers=outsider_headers)
    assert denied_splits.status_code == 404
    assert client.get("/api/v1/analytics/royalties", headers=outsider_headers).json() == []
