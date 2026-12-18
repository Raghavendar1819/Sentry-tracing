from fastapi.testclient import TestClient
from app.main import app

def test_health_endpoint():
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "UP"

def test_sites_endpoint():
    with TestClient(app) as client:
        response = client.get("/sites")
    assert response.status_code == 200
    assert response.json()["count"] == 3
    assert "SITE001" in response.json()["sites"]

def test_investigate_validation():
    with TestClient(app) as client:
        response = client.post("/investigate", json={"question": "short"})
    assert response.status_code == 422
