
import asyncio

from app.database.redis_client import redis_client
from app.services.rate_limiter import check_rate_limit


async def main():
    user_id = "token_limit_test_user"

    try:
        for request_number in range(1, 12):
            result = await check_rate_limit(
                user_id=user_id,
                limit=10,
                window_seconds=3600,
                algorithm="token_bucket",
            )

            print(
                f"Request {request_number}: "
                f"Allowed={result['allowed']}, "
                f"Remaining={result['remaining']}"
            )

    finally:
        await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
