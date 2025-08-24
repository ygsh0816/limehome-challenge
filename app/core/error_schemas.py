"""
Standardized error response schemas for consistent API error handling.
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict


class ErrorDetail(BaseModel):
    """Individual error detail."""

    field: Optional[str] = None
    message: str
    code: Optional[str] = None


class ErrorResponse(BaseModel):
    """Standardized error response structure."""

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "BookingConflictError",
                "message": "The given guest name cannot book the same unit multiple times",
                "code": "BOOKING_CONFLICT",
                "status_code": 409,
                "details": {"guest_name": "John Doe", "unit_id": "101"},
            }
        }
    )

    error: str
    message: str
    code: str
    status_code: int
    details: Optional[Dict[str, Any]] = None
    errors: Optional[list[ErrorDetail]] = None
