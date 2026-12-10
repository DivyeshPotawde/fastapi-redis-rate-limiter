
from fastapi import APIRouter, Depends

from app.services.auth import require_admin
from app.models.schemas import RateLimitConfig
from app.controllers.config_controller import update_user_config
from app.services.rate_limiter import reset_rate_limit_state

router = APIRouter(prefix="/api", tags=["Admin"])


@router.post("/config")
async def update_config(
    config: RateLimitConfig,
    admin: dict = Depends(require_admin)
):
    # Only authenticated admins can update configurations
    return await update_user_config(config)


@router.post("/test/reset/{user_id}")
async def reset_user_state(
    user_id: str,
    admin: dict = Depends(require_admin)
):
    return await reset_rate_limit_state(user_id)