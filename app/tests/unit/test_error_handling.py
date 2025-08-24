"""
Tests for standardized error handling and response schemas.
"""

from app.core.error_schemas import ErrorResponse
from app.core.exceptions import BookingConflictError, BookingNotFoundError


class TestStandardizedErrorHandling:
    """Test standardized error handling and response schemas."""

    def test_booking_conflict_error_to_schema(self):
        """Test BookingConflictError converts to proper schema."""
        error = BookingConflictError(
            "The given guest name cannot book the same unit multiple times",
            details={
                "guest_name": "John Doe",
                "unit_id": "101",
                "existing_booking_id": 1,
            },
        )

        schema = error.to_schema()

        assert isinstance(schema, ErrorResponse)
        assert schema.error == "BookingConflictError"
        assert (
            schema.message
            == "The given guest name cannot book the same unit multiple times"
        )
        assert schema.code == "BOOKING_CONFLICT"
        assert schema.status_code == 409
        assert schema.details == {
            "guest_name": "John Doe",
            "unit_id": "101",
            "existing_booking_id": 1,
        }

    def test_booking_not_found_error_to_schema(self):
        """Test BookingNotFoundError converts to proper schema."""
        error = BookingNotFoundError(
            "Booking with ID 999 not found", details={"booking_id": 999}
        )

        schema = error.to_schema()

        assert isinstance(schema, ErrorResponse)
        assert schema.error == "BookingNotFoundError"
        assert schema.message == "Booking with ID 999 not found"
        assert schema.code == "BOOKING_NOT_FOUND"
        assert schema.status_code == 404
        assert schema.details == {"booking_id": 999}

    def test_error_schema_serialization(self):
        """Test error schema can be serialized to dict."""
        error = BookingConflictError(
            "Unit is already occupied",
            details={
                "unit_id": "101",
                "check_in_date": "2023-05-21",
                "number_of_nights": 3,
            },
        )

        schema = error.to_schema()
        serialized = schema.model_dump(exclude_none=True)

        expected = {
            "error": "BookingConflictError",
            "message": "Unit is already occupied",
            "code": "BOOKING_CONFLICT",
            "status_code": 409,
            "details": {
                "unit_id": "101",
                "check_in_date": "2023-05-21",
                "number_of_nights": 3,
            },
        }

        assert serialized == expected

    def test_error_schema_without_details(self):
        """Test error schema works without details."""
        error = BookingNotFoundError("Booking not found")
        schema = error.to_schema()
        serialized = schema.model_dump(exclude_none=True)

        # Details should be excluded when None
        assert "details" not in serialized
        assert serialized["message"] == "Booking not found"
        assert serialized["status_code"] == 404
