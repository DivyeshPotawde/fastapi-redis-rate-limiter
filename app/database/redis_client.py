
import os
from dotenv import load_dotenv
from redis.asyncio import Redis

load_dotenv()

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

redis_client = Redis.from_url(
    REDIS_URL,
    decode_responses=True
)


async def check_redis_connection() -> bool:
    return await redis_client.ping()


async def close_redis_connection() -> None:
    await redis_client.aclose()
