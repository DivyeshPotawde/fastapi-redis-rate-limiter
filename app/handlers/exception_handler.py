
from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import (
    RateLimitExceededException,
    InvalidAPIKeyException,
    AdminAccessDeniedException
)


async def rate_limit_exception_handler(
    request: Request,
    exc: RateLimitExceededException
):
    return JSONResponse(
        status_code=429,
        content={
            "success": False,
            "error_code": "RATE_LIMIT_EXCEEDED",
            "message": "Rate limit exceeded. Please try again later.",
            "marathi_message": "तुमची विनंती मर्यादा पूर्ण झाली आहे. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा."
        },
        headers=exc.headers
    )


async def invalid_api_key_handler(
    request: Request,
    exc: InvalidAPIKeyException
):
    return JSONResponse(
        status_code=401,
        content={
            "success": False,
            "error_code": "INVALID_API_KEY",
            "message": "Invalid or missing API key.",
            "marathi_message": "अवैध किंवा API Key दिलेली नाही."
        }
    )


async def admin_access_denied_handler(
    request: Request,
    exc: AdminAccessDeniedException
):
    return JSONResponse(
        status_code=403,
        content={
            "success": False,
            "error_code": "ADMIN_ACCESS_DENIED",
            "message": "Admin access required.",
            "marathi_message": "ही सुविधा वापरण्यासाठी Admin परवानगी आवश्यक आहे."
        }
    )



async def internal_server_error_handler(
    request: Request,
    exc: Exception
):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error_code": "INTERNAL_SERVER_ERROR",
            "message": "Something went wrong. Please try again later.",
            "marathi_message": "काहीतरी चूक झाली आहे. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा."
        }
    )
