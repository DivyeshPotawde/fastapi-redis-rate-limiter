
from app.database.redis_client import redis_client
from app.core.config import DEFAULT_RATE_LIMIT, DEFAULT_WINDOW_SECONDS

from app.services.rate_limiter import check_rate_limit

async def save_rate_limit_config(    #user ki configuration Redis mein save karta hai.
    user_id: str,
    limit: int,
    window_seconds: int,
    algorithm: str,
) -> dict:
    """Save one user's rate-limit configuration in Redis."""

    redis_key = f"rate_config:{user_id}"

    config = {
        "user_id": user_id,
        "limit": str(limit),
        "window_seconds": str(window_seconds),
        "algorithm": algorithm,
    }

    await redis_client.hset(redis_key, mapping=config)   #hashing

    return await get_rate_limit_config(user_id)


async def get_rate_limit_config(user_id: str) -> dict:     #get
    """Retrieve a user's configuration, or return defaults."""

    redis_key = f"rate_config:{user_id}"
    config = await redis_client.hgetall(redis_key)  #retrieve all saved

    if not config:
        return {
            "user_id": user_id,
            "limit": DEFAULT_RATE_LIMIT,
            "window_seconds": DEFAULT_WINDOW_SECONDS,
            "algorithm": "token_bucket",
        }

    return {
        "user_id": config["user_id"],
        "limit": int(config["limit"]),
        "window_seconds": int(config["window_seconds"]),
        "algorithm": config["algorithm"],
    }


async def check_user_rate_limit(user_id: str) -> dict:
    # Step 1: Redis se user ki configuration get karo
    config = await get_rate_limit_config(user_id)

    # Step 2: Configuration ke according request check karo
    result = await check_rate_limit(
        user_id=user_id,
        limit=config["limit"],
        window_seconds=config["window_seconds"],
        algorithm=config["algorithm"],
    )

    return result