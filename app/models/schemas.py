
from typing import Literal

from pydantic import BaseModel, Field


class RateLimitConfig(BaseModel):
    user_id: str = Field(min_length=1)
    limit: int = Field(gt=0, le=10000)
    window_seconds: int = Field(gt=0, le=86400)
    algorithm: Literal["fixed_window", "token_bucket"] = "token_bucket"

#struct def
class RateLimitStatus(BaseModel):
    user_id: str
    limit: int
    remaining: int
    algorithm: str


class APIResponse(BaseModel):
    message: str
