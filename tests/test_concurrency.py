
import asyncio
import pytest
from httpx import ASGITransport, AsyncClient
from redis.asyncio import Redis

from app.main import app
from app.core.config import REDIS_URL


@pytest.mark.asyncio
async def test_100_concurrent_requests():

    # Connect to Redis
    redis = Redis.from_url(
        REDIS_URL,
        decode_responses=True
    )

    try:
        # Configure user limit
        await redis.hset(
            "rate_config:user_101",
            mapping={
                "user_id": "user_101",
                "limit": "10",
                "window_seconds": "60",
                "algorithm": "fixed_window"
            }
        )

        # Clear previous counter
        await redis.delete("rate_limit:fixed:user_101")

        # Create API client
        transport = ASGITransport(app=app)

        async with AsyncClient(
            transport=transport,
            base_url="http://test"
        ) as client:

            headers = {
                "X-API-Key": "demo-user-101-key"
            }

            # Send 100 requests simultaneously
            tasks = [
                client.get("/api/data", headers=headers)
                for _ in range(100)
            ]

            responses = await asyncio.gather(*tasks)

            # Count successful and rejected requests
            successful = sum(
                response.status_code == 200
                for response in responses
            )

            rejected = sum(
                response.status_code == 429
                for response in responses
            )

            print("\nTotal requests:", len(responses))
            print("Successful:", successful)
            print("Rejected:", rejected)

            # Verify concurrency results
            assert successful == 10
            assert rejected == 90

    finally:
        # Clear test counter
        await redis.delete("rate_limit:fixed:user_101")

        # Close Redis connection
        await redis.aclose()
