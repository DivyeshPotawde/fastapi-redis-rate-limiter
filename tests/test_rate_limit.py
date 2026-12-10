# Limit ke andar requests allow hoti hain.
# Limit cross hone par HTTP 429 milta hai.
# Different users ki limits independent hain.



import pytest
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis

from app.main import app
from app.core.config import REDIS_URL


@pytest.mark.asyncio
async def test_rate_limit_exceeded():
    # Create Redis client for this test
    redis = Redis.from_url(
        REDIS_URL,
        decode_responses=True
    )

    try:
        # Set user_101 limit to 2 requests
        await redis.hset(
            "rate_config:user_101",
            mapping={
                "user_id": "user_101",
                "limit": "2",
                "window_seconds": "60",
                "algorithm": "fixed_window"
            }
        )

        # Clear old request counter
        await redis.delete("rate_limit:fixed:user_101")

        # Use the same async event loop for API requests
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test"
        ) as client:

            headers = {
                "X-API-Key": "demo-user-101-key"
            }

            # Send three API requests
            response1 = await client.get(
                "/api/data", headers=headers
            )
            response2 = await client.get(
                "/api/data", headers=headers
            )
            response3 = await client.get(
                "/api/data", headers=headers
            )

            # First two pass, third is rejected
            assert response1.status_code == 200
            assert response2.status_code == 200
            assert response3.status_code == 429

    finally:
        # Close test Redis connection
        await redis.aclose()


#.\.venv\Scripts\python.exe -m pytest tests/test_rate_limit.py -v