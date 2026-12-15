from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_root_returns_service_information():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "NOVA VIDEO AI"
    assert data["status"] == "running"


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_generation_capabilities_report_engine_not_configured():
    response = client.get("/api/v1/generation/capabilities")
    assert response.status_code == 200
    assert response.json()["engine_status"] == "not_configured"


def test_generate_is_not_available_until_video_engine_is_connected():
    response = client.post(
        "/api/v1/generate",
        json={
            "prompt": "A red balloon floating over a quiet city",
            "duration_seconds": 5,
            "aspect_ratio": "16:9",
        },
    )
    assert response.status_code == 503
    assert "not connected yet" in response.json()["detail"]["message"]


def test_generate_rejects_invalid_duration():
    response = client.post(
        "/api/v1/generate",
        json={
            "prompt": "A red balloon floating over a quiet city",
            "duration_seconds": 30,
            "aspect_ratio": "16:9",
        },
    )
    assert response.status_code == 422
