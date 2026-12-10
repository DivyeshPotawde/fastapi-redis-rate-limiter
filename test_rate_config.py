
import asyncio

from app.database.redis_client import redis_client
from app.services.rate_limit_config import (
    save_rate_limit_config,
    get_rate_limit_config,
)


async def main():
    try:
        saved = await save_rate_limit_config(
            user_id="config_test_user",
            limit=5,
            window_seconds=30,
            algorithm="fixed_window",
        )
        print("Saved config:", saved)

        retrieved = await get_rate_limit_config("config_test_user")
        print("Retrieved config:", retrieved)

        default_config = await get_rate_limit_config("new_test_user")
        print("Default config:", default_config)

    finally:
        await redis_client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
