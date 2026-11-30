from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_returns_database_status():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_version_endpoint():
    response = client.get("/api/v1/system/version")
    assert response.status_code == 200
    assert response.json()["version"] == "1.8.0"
