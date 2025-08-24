"""
Custom exception hierarchy for the booking system.
Provides business-specific exceptions with proper error handling.
"""

from typing import Any, Dict, Optional

from .error_schemas import ErrorResponse


class BookingServiceException(Exception):
    """Base exception for all booking service errors."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.message = message
        self.error_code = error_code or self._get_default_error_code()
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

    def _get_default_error_code(self) -> str:
        """Generate default error code from class name."""
        # Convert CamelCase to UPPER_SNAKE_CASE
        import re

        name = self.__class__.__name__
        # Remove 'Error' suffix if present
        if name.endswith("Error"):
            name = name[:-5]
        # Convert to snake_case and uppercase
        snake_case = re.sub("([a-z0-9])([A-Z])", r"\1_\2", name).upper()
        return snake_case

    def to_schema(self) -> ErrorResponse:
        """Convert exception to standardized error response schema."""
        return ErrorResponse(
            error=self.__class__.__name__,
            message=self.message,
            code=self.error_code,
            status_code=self.status_code,
            details=self.details if self.details else None,
        )


class BookingConflictError(BookingServiceException):
    """Raised when booking conflicts with existing bookings."""

    ERROR_CODE = "BOOKING_CONFLICT"
    STATUS_CODE = 409

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code=self.ERROR_CODE,
            status_code=self.STATUS_CODE,
            details=details,
        )


class BookingNotFoundError(BookingServiceException):
    """Raised when a booking is not found."""

    ERROR_CODE = "BOOKING_NOT_FOUND"
    STATUS_CODE = 404

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code=self.ERROR_CODE,
            status_code=self.STATUS_CODE,
            details=details,
        )


class BookingValidationError(BookingServiceException):
    """Raised when booking data validation fails."""

    ERROR_CODE = "BOOKING_VALIDATION_ERROR"
    STATUS_CODE = 400

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code=self.ERROR_CODE,
            status_code=self.STATUS_CODE,
            details=details,
        )
