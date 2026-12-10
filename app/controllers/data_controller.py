
from fastapi import Response

from app.services.rate_limit_config import (
    check_user_rate_limit,
    get_rate_limit_config
)

from app.core.exceptions import RateLimitExceededException


async def get_data(current_user: dict, response: Response) -> dict:

    user_id = current_user["user_id"]

    result = await check_user_rate_limit(user_id)

    # Rate limit headers
    response.headers["X-RateLimit-Limit"] = str(result["limit"])
    response.headers["X-RateLimit-Remaining"] = str(result["remaining"])
    response.headers["X-RateLimit-Algorithm"] = result["algorithm"]

    # Raise custom exception when limit is exceeded
    if not result["allowed"]:

        raise RateLimitExceededException(
            retry_after=result["retry_after"],
            headers={
                "Retry-After": str(result["retry_after"]),
                "X-RateLimit-Limit": str(result["limit"]),
                "X-RateLimit-Remaining": str(result["remaining"]),
                "X-RateLimit-Algorithm": result["algorithm"]
            }
        )

    return {
        "message": "Request successful!",
        "user_id": user_id,
        "rate_limit": result
    }


async def get_status(current_user: dict) -> dict:

    user_id = current_user["user_id"]

    config = await get_rate_limit_config(user_id)

    return {
        "user_id": user_id,
        "limit": config["limit"],
        "window_seconds": config["window_seconds"],
        "algorithm": config["algorithm"],
        "message": "Rate limit status fetched successfully"
    }
