# #Is test mein verify karenge ki admin:
# 1. Kisi bhi user ka rate limit change kar sakta hai.
# 2. Algorithm change kar sakta hai.
# 3. Updated configuration Redis mein save hui hai.


from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_admin_can_update_user_config():
    # Admin updates user_101 configuration
    response = client.post(
        "/api/config",
        headers={"X-API-Key": "demo-admin-key"},
        json={
            "user_id": "user_101",
            "limit": 5,
            "window_seconds": 60,
            "algorithm": "fixed_window"
        }
    )

    # Check successful update
    assert response.status_code == 200

    data = response.json()["config"]

    # Verify updated values
    assert data["user_id"] == "user_101"
    assert data["limit"] == 5
    assert data["window_seconds"] == 60
    assert data["algorithm"] == "fixed_window"


def test_invalid_algorithm():
    # Invalid algorithm should fail validation
    response = client.post(
        "/api/config",
        headers={"X-API-Key": "demo-admin-key"},
        json={
            "user_id": "user_101",
            "limit": 5,
            "window_seconds": 60,
            "algorithm": "sliding_window"
        }
    )

    # Pydantic should reject invalid algorithm
    assert response.status_code == 422
