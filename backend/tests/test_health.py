from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_health_endpoint():

    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "DataCrew AI"


def test_readiness_endpoint():

    client = TestClient(create_app())

    response = client.get("/api/v1/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"


def test_unknown_endpoint():

    client = TestClient(create_app())

    response = client.get("/api/v1/unknown")

    assert response.status_code == 404