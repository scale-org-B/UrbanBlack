import pytest
from fastapi.testclient import TestClient
from api.app import app

client = TestClient(app)


def test_home():
    response = client.get("/")
    assert response.status_code == 200
    assert "Geo Anomaly Detection API Running" in response.json()["message"]


def test_detect_anomaly():
    data = {
        "lat": 40.7128,
        "lng": -74.0060,
        "speed": 50.0
    }

    response = client.post("/detect-anomaly", json=data)
    assert response.status_code == 200

    result = response.json()
    assert "anomaly" in result
    assert "severity" in result
    assert "score" in result

    print(f"Anomaly detection result: {result}")


def test_detect_anomaly_invalid():
    data = {
        "lat": 40.7128,
        # missing lng and speed
    }

    response = client.post("/detect-anomaly", json=data)
    assert response.status_code == 422  # Validation error


def test_get_map_fallback():
    # Test map endpoint with invalid API key (should return fallback)
    data = {
        "lat": 40.7128,
        "lng": -74.0060,
        "zoom": 15
    }

    response = client.post("/get-map", json=data)
    assert response.status_code == 200  # Should not raise exception

    result = response.json()
    assert "status" in result
    assert result["status"] == "fallback"
    assert "message" in result
    assert "coordinates" in result

    print(f"Map fallback result: {result}")


if __name__ == "__main__":
    test_home()
    test_detect_anomaly()
    test_detect_anomaly_invalid()
    test_get_map_fallback()
    print("API tests passed!")