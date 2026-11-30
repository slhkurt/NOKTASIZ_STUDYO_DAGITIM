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
        "ISRC,date,streams,gross_revenue,currency\\n"
        "TRABC2600001,2026-10-01,10,0.100000,USD\\n"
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
