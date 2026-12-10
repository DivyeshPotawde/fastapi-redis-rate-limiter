
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pathlib import Path

from app.routes.data_routes import router as data_router
from app.routes.config_routes import router as config_router

from app.handlers.exception_handler import (
    rate_limit_exception_handler,
    invalid_api_key_handler,
    admin_access_denied_handler,
    internal_server_error_handler
)

# Custom exceptions
from app.core.exceptions import (
    RateLimitExceededException,
    InvalidAPIKeyException,
    AdminAccessDeniedException
)

# Custom exception handlers
from app.handlers.exception_handler import (
    rate_limit_exception_handler,
    invalid_api_key_handler,
    admin_access_denied_handler
)


app = FastAPI(
    title="Rate Limiter API",
    description="API with Redis-based rate limiting",
    version="1.0.0"
)

# Register custom exception handlers
app.add_exception_handler(
    RateLimitExceededException,
    rate_limit_exception_handler
)

app.add_exception_handler(
    InvalidAPIKeyException,
    invalid_api_key_handler
)

app.add_exception_handler(
    AdminAccessDeniedException,
    admin_access_denied_handler
)

app.add_exception_handler(
    Exception,
    internal_server_error_handler
)

# Register API routes
app.include_router(data_router)
app.include_router(config_router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "Rate Limiter API is running"
    }


@app.get("/dashboard", include_in_schema=False)
async def dashboard():
    file_path = Path(__file__).parent / "dashboard.html"
    return FileResponse(file_path)
