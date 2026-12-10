
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_valid_user_can_access_status():
    # Valid user API key should return 200
    response = client.get(
        "/api/status",
        headers={"X-API-Key": "demo-user-101-key"}
    )

    assert response.status_code == 200


def test_missing_api_key():
    # Missing API key should return 401
    response = client.get("/api/status")

    assert response.status_code == 401


def test_user_cannot_update_config():
    # Normal user should not have admin permission
    response = client.post(
        "/api/config",
        headers={"X-API-Key": "demo-user-101-key"},
        json={
            "user_id": "user_102",
            "limit": 5,
            "window_seconds": 60,
            "algorithm": "fixed_window"
        }
    )

    assert response.status_code == 403
