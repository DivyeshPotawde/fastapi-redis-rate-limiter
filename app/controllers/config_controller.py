
from app.services.rate_limit_config import save_rate_limit_config


async def update_user_config(config) -> dict:
    # Save the admin's new configuration in Redis
    result = await save_rate_limit_config(
        user_id=config.user_id,
        limit=config.limit,
        window_seconds=config.window_seconds,
        algorithm=config.algorithm
    )

    # Return the updated configuration
    return {
        "message": "Rate limit configuration updated successfully",
        "config": result
    }
