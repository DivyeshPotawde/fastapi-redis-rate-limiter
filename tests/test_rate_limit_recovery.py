#test for rate imit recovery
#Matlab rate limit window expire hone ke baad user dobara API access kar sakta hai.
## Set limit to 2 requests per 2 seconds

# What did we verify?
# 1. First request → 200 OK
# 2. Second request → 200 OK
# 3. Third request → 429 Too Many Requests
# 4. Waited 2.5 seconds → rate limit expired
# 5. Fourth request → 200 OK
import asyncio
import pytest
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis

from app.main import app
from app.core.config import REDIS_URL


@pytest.mark.asyncio
async def test_rate_limit_recovers_after_window():

    # Create Redis connection
    redis = Redis.from_url(
        REDIS_URL,
        decode_responses=True
    )

    try:
        # Set limit to 2 requests per 2 seconds
        await redis.hset(
            "rate_config:user_101",
            mapping={
                "user_id": "user_101",
                "limit": "2",
                "window_seconds": "2",
                "algorithm": "fixed_window"
            }
        )

        # Clear previous counter
        await redis.delete("rate_limit:fixed:user_101")

        # Create API test client
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test"
        ) as client:

            headers = {
                "X-API-Key": "demo-user-101-key"
            }

            # First two requests should succeed
            response1 = await client.get(
                "/api/data", headers=headers
            )
            response2 = await client.get(
                "/api/data", headers=headers
            )

            # Third request should be rejected
            response3 = await client.get(
                "/api/data", headers=headers
            )

            assert response1.status_code == 200
            assert response2.status_code == 200
            assert response3.status_code == 429

            # Wait for the rate limit window to expire
            await asyncio.sleep(2.5)

            # User should be allowed again
            response4 = await client.get(
                "/api/data", headers=headers
            )

            assert response4.status_code == 200

    finally:
        # Clear test counter
        await redis.delete("rate_limit:fixed:user_101")

        # Close Redis connection
        await redis.aclose()

#.\.venv\Scripts\python.exe -m pytest tests/test_rate_limit_recovery.py -v