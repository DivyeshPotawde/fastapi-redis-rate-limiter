import asyncio

from app.database.redis_client import redis_client
from app.services.rate_limit_config import (
    save_rate_limit_config,
    check_user_rate_limit,
)


async def main():
    try:
        # Save user configuration
        await save_rate_limit_config(
            user_id="wrapper_test_user",
            limit=3,
            window_seconds=60,
            algorithm="fixed_window",
        )

        # Check rate limit using saved configuration
        result = await check_user_rate_limit("wrapper_test_user")

        print("Rate Limit Result:", result)

    finally:
        await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(main())