
from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from app.core.config import API_KEYS

from app.core.exceptions import (
    InvalidAPIKeyException,
    AdminAccessDeniedException
)


api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False
)


def get_current_user(
    api_key: str = Security(api_key_header)
) -> dict:

    if not api_key or api_key not in API_KEYS:
        raise InvalidAPIKeyException()

    return API_KEYS[api_key]


def require_admin(
    current_user: dict = Depends(get_current_user)
) -> dict:

    if current_user["role"] != "admin":
        raise AdminAccessDeniedException()

    return current_user
