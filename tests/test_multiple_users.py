#in this test we test 2 user limit should not intersect or ffect each other
#we give different limits to 2 users and test


import pytest
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis

from app.main import app
from app.core.config import REDIS_URL


@pytest.mark.asyncio
async def test_multiple_users_have_independent_limits():

    # Create Redis connection
    redis = Redis.from_url(
        REDIS_URL,
        decode_responses=True
    )

    try:
        # Set user 101 limit to 2
        await redis.hset(
            "rate_config:user_101",
            mapping={
                "user_id": "user_101",
                "limit": "2",
                "window_seconds": "60",
                "algorithm": "fixed_window"
            }
        )

        # Set user 102 limit to 3
        await redis.hset(
            "rate_config:user_102",
            mapping={
                "user_id": "user_102",
                "limit": "3",
                "window_seconds": "60",
                "algorithm": "fixed_window"
            }
        )

        # Clear previous request counters
        await redis.delete(
            "rate_limit:fixed:user_101",
            "rate_limit:fixed:user_102"
        )

        # Create API test client
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test"
        ) as client:

            # User 101 makes 3 requests
            user101_headers = {
                "X-API-Key": "demo-user-101-key"
            }

            user101_responses = []

            for _ in range(3):
                response = await client.get(
                    "/api/data",
                    headers=user101_headers
                )
                user101_responses.append(response.status_code)

            # User 102 makes 4 requests
            user102_headers = {
                "X-API-Key": "demo-user-102-key"
            }

            user102_responses = []

            for _ in range(4):
                response = await client.get(
                    "/api/data",
                    headers=user102_headers
                )
                user102_responses.append(response.status_code)

            # Verify independent limits
            assert user101_responses == [200, 200, 429]
            assert user102_responses == [200, 200, 200, 429]

    finally:
        # Clear test counters
        await redis.delete(
            "rate_limit:fixed:user_101",
            "rate_limit:fixed:user_102"
        )

        # Close Redis connection
        await redis.aclose()

#.\.venv\Scripts\python.exe -m pytest tests/test_multiple_users.py -v