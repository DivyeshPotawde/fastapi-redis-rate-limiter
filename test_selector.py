
import asyncio

from app.database.redis_client import redis_client
from app.services.rate_limiter import check_rate_limit


async def main():
    try:
        fixed_result = await check_rate_limit(
            "selector_fixed_test", 10, 60, "fixed_window"
        )
        print("Fixed Window:", fixed_result)

        token_result = await check_rate_limit(
            "selector_token_test", 10, 60, "token_bucket"
        )
        print("Token Bucket:", token_result)

    finally:
        await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
