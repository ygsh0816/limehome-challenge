"""
Global exception handlers for FastAPI application.
Provides consistent error response formatting across all endpoints.
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from .error_schemas import ErrorDetail, ErrorResponse
from .exceptions import BookingServiceException


async def booking_service_exception_handler(
    request: Request, exc: BookingServiceException
) -> JSONResponse:
    """Handle custom booking service exceptions."""
    error_response = exc.to_schema()
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(exclude_none=True),
    )


async def validation_exception_handler(
    request: Request, exc: ValidationError
) -> JSONResponse:
    """Handle Pydantic validation errors."""
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"]) if error["loc"] else None
        errors.append(
            ErrorDetail(field=field, message=error["msg"], code=error["type"])
        )

    error_response = ErrorResponse(
        error="ValidationError",
        message="Request validation failed",
        code="VALIDATION_ERROR",
        status_code=422,
        errors=errors,
    )

    return JSONResponse(
        status_code=422, content=error_response.model_dump(exclude_none=True)
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions."""
    error_response = ErrorResponse(
        error="InternalServerError",
        message="An unexpected error occurred",
        code="INTERNAL_SERVER_ERROR",
        status_code=500,
    )

    return JSONResponse(
        status_code=500, content=error_response.model_dump(exclude_none=True)
    )
