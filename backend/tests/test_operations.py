from fastapi.testclient import TestClient

from app.api.v1.routes.operations import _backup_overview
from app.main import app

client = TestClient(app)


def test_operations_overview_requires_authentication():
    response = client.get("/api/v1/admin/operations/overview")
    assert response.status_code == 401


def test_backup_overview_reports_missing_directory(tmp_path):
    result = _backup_overview(str(tmp_path / "not-mounted"), 129600)
    assert result["status"] == "not_mounted"


def test_backup_overview_reports_present_and_stale_archives(tmp_path):
    archive = tmp_path / "noktasiz-test.tar.gz.enc"
    archive.write_bytes(b"encrypted")
    archive.with_name(archive.name + ".hmac").write_text("placeholder")
    archive.touch()
    present = _backup_overview(str(tmp_path), 129600, now=archive.stat().st_mtime + 60)
    stale = _backup_overview(str(tmp_path), 30, now=archive.stat().st_mtime + 60)
    assert present["status"] == "present"
    assert present["hmac_sidecar_present"] is True
    assert present["integrity"] == "not_checked_by_api"
    assert stale["status"] == "stale"
