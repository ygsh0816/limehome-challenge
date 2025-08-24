"""
Integration tests for booking API endpoints.
Tests the full HTTP API with real database interactions.
"""

from datetime import timedelta

import pytest

from app.core.exceptions import BookingConflictError, BookingNotFoundError


@pytest.mark.integration
@pytest.mark.api
class TestBookingAPI:
    """Integration tests for booking API endpoints."""

    def assert_error_response(self, response, exception_class):
        """Helper method to assert error response matches exception class."""
        assert response.status_code == exception_class.STATUS_CODE
        error_data = response.json()
        assert error_data["code"] == exception_class.ERROR_CODE
        assert error_data["error"] == exception_class.__name__
        assert len(error_data["message"]) > 0
        return error_data

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "Booking service" in data["message"]

    def test_create_booking_success(self, client, sample_booking_data):
        """Test successful booking creation via API."""
        response = client.post("/api/v1/booking", json=sample_booking_data)

        assert response.status_code == 201
        response_data = response.json()
        assert {k: response_data[k] for k in sample_booking_data} == sample_booking_data

    def test_create_booking_invalid_data(self, client):
        """Test booking creation with invalid data."""
        invalid_data = {
            "guest_name": "",  # Empty name
            "unit_id": "101",
            "check_in_date": "2023-05-21",
            "number_of_nights": 0,  # Invalid nights
        }

        response = client.post("/api/v1/booking", json=invalid_data)
        assert response.status_code == 422  # Validation error

    def test_create_booking_missing_fields(self, client):
        """Test booking creation with missing required fields."""
        incomplete_data = {
            "guest_name": "John Doe"
            # Missing other required fields
        }

        response = client.post("/api/v1/booking", json=incomplete_data)
        assert response.status_code == 422

    def test_create_booking_same_guest_same_unit(self, client, sample_booking_data):
        """Test preventing same guest from booking same unit twice."""
        # Create first booking
        response1 = client.post("/api/v1/booking", json=sample_booking_data)
        assert response1.status_code == 201

        # Try to create duplicate booking
        response2 = client.post("/api/v1/booking", json=sample_booking_data)

        # Use helper method to assert error response
        self.assert_error_response(response2, BookingConflictError)

    def test_create_booking_overlapping_dates(
        self, client, sample_booking_data, overlapping_booking_data
    ):
        """Test preventing overlapping bookings."""
        # Create first booking
        response1 = client.post("/api/v1/booking", json=sample_booking_data)
        assert response1.status_code == 201

        # Try to create overlapping booking
        response2 = client.post("/api/v1/booking", json=overlapping_booking_data)

        # Use helper method to assert error response
        self.assert_error_response(response2, BookingConflictError)

    def test_create_booking_non_overlapping_dates(
        self, client, sample_booking_data, non_overlapping_booking_data
    ):
        """Test allowing non-overlapping bookings."""
        # Create first booking
        response1 = client.post("/api/v1/booking", json=sample_booking_data)
        assert response1.status_code == 201

        # Create non-overlapping booking
        response2 = client.post("/api/v1/booking", json=non_overlapping_booking_data)
        assert response2.status_code == 201

        data2 = response2.json()
        assert data2["guest_name"] == non_overlapping_booking_data["guest_name"]

    def test_get_booking_success(self, client, sample_booking_data):
        """Test successful booking retrieval."""
        # Create booking
        create_response = client.post("/api/v1/booking", json=sample_booking_data)
        booking_id = create_response.json()["id"]

        # Retrieve booking
        get_response = client.get(f"/api/v1/booking/{booking_id}")
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["id"] == booking_id
        assert data["guest_name"] == sample_booking_data["guest_name"]

    def test_get_booking_not_found(self, client):
        """Test retrieving non-existent booking."""
        response = client.get("/api/v1/booking/999")

        # Use helper method to assert error response
        self.assert_error_response(response, BookingNotFoundError)

    def test_extend_booking_success(self, client, sample_booking_data):
        """Test successful booking extension."""
        # Create booking
        create_response = client.post("/api/v1/booking", json=sample_booking_data)
        booking_id = create_response.json()["id"]
        original_nights = create_response.json()["number_of_nights"]

        # Extend booking
        extension_data = {"additional_nights": 2}
        extend_response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=extension_data
        )
        assert extend_response.status_code == 200

        data = extend_response.json()
        assert data["number_of_nights"] == original_nights + 2

    def test_extend_booking_not_found(self, client):
        """Test extending non-existent booking."""
        extension_data = {"additional_nights": 2}
        response = client.patch("/api/v1/booking/999/extend", json=extension_data)
        assert response.status_code == 404

    def test_extend_booking_invalid_nights(self, client, sample_booking_data):
        """Test extending booking with invalid additional nights."""
        # Create booking
        create_response = client.post("/api/v1/booking", json=sample_booking_data)
        booking_id = create_response.json()["id"]

        # Try to extend with invalid nights
        extension_data = {"additional_nights": 0}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=extension_data
        )
        assert response.status_code == 422  # Validation error

    def test_extend_booking_with_conflict(
        self, client, sample_booking_data, fixed_date
    ):
        """Test extending booking that would conflict with another booking."""
        # Create first booking (3 nights)
        response1 = client.post("/api/v1/booking", json=sample_booking_data)
        booking_id = response1.json()["id"]

        # Create second booking that starts right after first one ends
        second_booking_data = {
            "guest_name": "Jane Smith",
            "unit_id": "101",
            "check_in_date": (fixed_date + timedelta(days=3)).strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        client.post("/api/v1/booking", json=second_booking_data)

        # Try to extend first booking - should conflict with second
        extension_data = {"additional_nights": 2}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=extension_data
        )
        # Use helper method to assert error response
        self.assert_error_response(response, BookingConflictError)

    def test_booking_workflow_complete(self, client, fixed_date):
        """Test complete booking workflow."""
        # 1. Create initial booking
        booking_data = {
            "guest_name": "Alice Johnson",
            "unit_id": "201",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }

        create_response = client.post("/api/v1/booking", json=booking_data)
        assert create_response.status_code == 201
        booking_id = create_response.json()["id"]

        # 2. Retrieve the booking
        get_response = client.get(f"/api/v1/booking/{booking_id}")
        assert get_response.status_code == 200
        assert get_response.json()["number_of_nights"] == 2

        # 3. Extend the booking
        extension_data = {"additional_nights": 3}
        extend_response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=extension_data
        )
        assert extend_response.status_code == 200
        assert extend_response.json()["number_of_nights"] == 5

        # 4. Verify the extension
        final_get_response = client.get(f"/api/v1/booking/{booking_id}")
        assert final_get_response.status_code == 200
        assert final_get_response.json()["number_of_nights"] == 5

    # EDGE CASES AND BOUNDARY CONDITIONS

    def test_create_booking_boundary_values(self, client, fixed_date):
        """Test booking creation with boundary values."""
        # Test minimum valid nights (1)
        min_nights_data = {
            "guest_name": "Min Nights Guest",
            "unit_id": "MIN001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 1,
        }
        response = client.post("/api/v1/booking", json=min_nights_data)
        assert response.status_code == 201

        # Test maximum valid nights (365)
        max_nights_data = {
            "guest_name": "Max Nights Guest",
            "unit_id": "MAX001",
            "check_in_date": (fixed_date + timedelta(days=400)).strftime("%Y-%m-%d"),
            "number_of_nights": 365,
        }
        response = client.post("/api/v1/booking", json=max_nights_data)
        assert response.status_code == 201

    def test_create_booking_invalid_boundary_values(self, client, fixed_date):
        """Test booking creation with invalid boundary values."""
        # Test zero nights (should fail)
        zero_nights_data = {
            "guest_name": "Zero Nights Guest",
            "unit_id": "ZERO001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 0,
        }
        response = client.post("/api/v1/booking", json=zero_nights_data)
        assert response.status_code == 422

        # Test negative nights (should fail)
        negative_nights_data = {
            "guest_name": "Negative Nights Guest",
            "unit_id": "NEG001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": -1,
        }
        response = client.post("/api/v1/booking", json=negative_nights_data)
        assert response.status_code == 422

        # Test too many nights (should fail)
        too_many_nights_data = {
            "guest_name": "Too Many Nights Guest",
            "unit_id": "TOO001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 366,
        }
        response = client.post("/api/v1/booking", json=too_many_nights_data)
        assert response.status_code == 422

    def test_create_booking_whitespace_handling(self, client, fixed_date):
        """Test booking creation with whitespace in names."""
        # Test leading/trailing whitespace (should be trimmed)
        whitespace_data = {
            "guest_name": "  John Doe  ",
            "unit_id": "  WS001  ",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        response = client.post("/api/v1/booking", json=whitespace_data)
        assert response.status_code == 201

        # Verify whitespace was trimmed
        data = response.json()
        assert data["guest_name"] == "John Doe"
        assert data["unit_id"] == "WS001"

    def test_create_booking_empty_strings(self, client, fixed_date):
        """Test booking creation with empty strings."""
        # Empty guest name
        empty_guest_data = {
            "guest_name": "",
            "unit_id": "EMPTY001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        response = client.post("/api/v1/booking", json=empty_guest_data)
        assert response.status_code == 422

        # Empty unit ID
        empty_unit_data = {
            "guest_name": "Empty Unit Guest",
            "unit_id": "",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        response = client.post("/api/v1/booking", json=empty_unit_data)
        assert response.status_code == 422

    def test_create_booking_same_guest_different_units_non_overlapping(
        self, client, fixed_date
    ):
        """Test same guest booking different units for non-overlapping dates (should succeed)."""
        guest_name = "Multi Unit Guest"

        # Create first booking
        first_booking_data = {
            "guest_name": guest_name,
            "unit_id": "UNIT001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 3,
        }
        response1 = client.post("/api/v1/booking", json=first_booking_data)
        assert response1.status_code == 201

        # Book different unit with same guest for non-overlapping dates (should succeed)
        second_booking_data = {
            "guest_name": guest_name,
            "unit_id": "UNIT002",
            "check_in_date": (fixed_date + timedelta(days=10)).strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        response2 = client.post("/api/v1/booking", json=second_booking_data)
        assert response2.status_code == 201
        assert response2.json()["guest_name"] == guest_name
        assert response2.json()["unit_id"] == "UNIT002"

    def test_create_booking_same_guest_different_units_overlapping(
        self, client, fixed_date
    ):
        """Test same guest trying to book different units for overlapping dates (should fail)."""
        guest_name = "Overlapping Guest"

        # Create first booking
        first_booking_data = {
            "guest_name": guest_name,
            "unit_id": "UNIT003",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 3,
        }
        response1 = client.post("/api/v1/booking", json=first_booking_data)
        assert response1.status_code == 201

        # Try to book different unit with overlapping dates (should fail)
        overlapping_booking_data = {
            "guest_name": guest_name,
            "unit_id": "UNIT004",
            "check_in_date": (fixed_date + timedelta(days=1)).strftime(
                "%Y-%m-%d"
            ),  # Overlaps with first booking
            "number_of_nights": 2,
        }
        response2 = client.post("/api/v1/booking", json=overlapping_booking_data)
        self.assert_error_response(response2, BookingConflictError)

    def test_create_booking_exact_date_boundaries(self, client, fixed_date):
        """Test bookings with exact date boundaries (touching but not overlapping)."""
        # First booking: 3 nights starting from fixed_date
        first_booking_data = {
            "guest_name": "First Guest",
            "unit_id": "BOUNDARY001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 3,
        }
        response1 = client.post("/api/v1/booking", json=first_booking_data)
        assert response1.status_code == 201

        # Second booking: starts exactly when first ends (should succeed)
        second_booking_data = {
            "guest_name": "Second Guest",
            "unit_id": "BOUNDARY001",
            "check_in_date": (fixed_date + timedelta(days=3)).strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        response2 = client.post("/api/v1/booking", json=second_booking_data)
        assert response2.status_code == 201

        # Third booking: ends exactly when first starts (should succeed)
        third_booking_data = {
            "guest_name": "Third Guest",
            "unit_id": "BOUNDARY001",
            "check_in_date": (fixed_date - timedelta(days=2)).strftime("%Y-%m-%d"),
            "number_of_nights": 2,
        }
        response3 = client.post("/api/v1/booking", json=third_booking_data)
        assert response3.status_code == 201

    def test_create_booking_partial_overlap_scenarios(self, client, fixed_date):
        """Test various partial overlap scenarios."""
        # Base booking: days 0-2 (3 nights)
        base_booking_data = {
            "guest_name": "Base Guest",
            "unit_id": "OVERLAP001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 3,
        }
        response = client.post("/api/v1/booking", json=base_booking_data)
        assert response.status_code == 201

        # Test overlap at the beginning (should fail)
        overlap_start_data = {
            "guest_name": "Overlap Start Guest",
            "unit_id": "OVERLAP001",
            "check_in_date": (fixed_date - timedelta(days=1)).strftime("%Y-%m-%d"),
            "number_of_nights": 2,  # Overlaps day 0
        }
        response = client.post("/api/v1/booking", json=overlap_start_data)
        self.assert_error_response(response, BookingConflictError)

        # Test overlap at the end (should fail)
        overlap_end_data = {
            "guest_name": "Overlap End Guest",
            "unit_id": "OVERLAP001",
            "check_in_date": (fixed_date + timedelta(days=2)).strftime("%Y-%m-%d"),
            "number_of_nights": 2,  # Overlaps day 2
        }
        response = client.post("/api/v1/booking", json=overlap_end_data)
        self.assert_error_response(response, BookingConflictError)

        # Test complete overlap (should fail)
        complete_overlap_data = {
            "guest_name": "Complete Overlap Guest",
            "unit_id": "OVERLAP001",
            "check_in_date": (fixed_date - timedelta(days=1)).strftime("%Y-%m-%d"),
            "number_of_nights": 5,  # Completely overlaps
        }
        response = client.post("/api/v1/booking", json=complete_overlap_data)
        self.assert_error_response(response, BookingConflictError)

    def test_extend_booking_boundary_values(self, client, sample_booking_data):
        """Test booking extension with boundary values."""
        # Create booking
        create_response = client.post("/api/v1/booking", json=sample_booking_data)
        booking_id = create_response.json()["id"]

        # Test minimum extension (1 night)
        min_extension_data = {"additional_nights": 1}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=min_extension_data
        )
        assert response.status_code == 200

        # Test maximum extension (365 nights)
        max_extension_data = {"additional_nights": 365}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=max_extension_data
        )
        assert response.status_code == 200

    def test_extend_booking_invalid_boundary_values(self, client, sample_booking_data):
        """Test booking extension with invalid boundary values."""
        # Create booking
        create_response = client.post("/api/v1/booking", json=sample_booking_data)
        booking_id = create_response.json()["id"]

        # Test zero extension (should fail)
        zero_extension_data = {"additional_nights": 0}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=zero_extension_data
        )
        assert response.status_code == 422

        # Test negative extension (should fail)
        negative_extension_data = {"additional_nights": -1}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=negative_extension_data
        )
        assert response.status_code == 422

        # Test too large extension (should fail)
        too_large_extension_data = {"additional_nights": 366}
        response = client.patch(
            f"/api/v1/booking/{booking_id}/extend", json=too_large_extension_data
        )
        assert response.status_code == 422

    def test_get_booking_invalid_ids(self, client):
        """Test getting bookings with invalid IDs."""
        # Test negative ID
        response = client.get("/api/v1/booking/-1")
        self.assert_error_response(response, BookingNotFoundError)

        # Test zero ID
        response = client.get("/api/v1/booking/0")
        self.assert_error_response(response, BookingNotFoundError)

        # Test very large ID
        response = client.get("/api/v1/booking/999999999")
        self.assert_error_response(response, BookingNotFoundError)

    def test_extend_booking_invalid_ids(self, client):
        """Test extending bookings with invalid IDs."""
        extension_data = {"additional_nights": 2}

        # Test negative ID
        response = client.patch("/api/v1/booking/-1/extend", json=extension_data)
        self.assert_error_response(response, BookingNotFoundError)

        # Test zero ID
        response = client.patch("/api/v1/booking/0/extend", json=extension_data)
        self.assert_error_response(response, BookingNotFoundError)

        # Test very large ID
        response = client.patch("/api/v1/booking/999999999/extend", json=extension_data)
        self.assert_error_response(response, BookingNotFoundError)

    def test_malformed_json_requests(self, client):
        """Test API endpoints with malformed JSON."""
        # Test create booking with malformed JSON
        response = client.post(
            "/api/v1/booking",
            data='{"guest_name": "John", "invalid_json":}',  # Malformed JSON
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

        # Test extend booking with malformed JSON
        response = client.patch(
            "/api/v1/booking/1/extend",
            data='{"additional_nights": 2, "invalid":}',  # Malformed JSON
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422

    def test_unsupported_http_methods(self, client):
        """Test unsupported HTTP methods on endpoints."""
        # Test PUT on create endpoint (should be POST)
        response = client.put("/api/v1/booking", json={"test": "data"})
        assert response.status_code == 405  # Method Not Allowed

        # Test DELETE on get endpoint
        response = client.delete("/api/v1/booking/1")
        assert response.status_code == 405  # Method Not Allowed

        # Test POST on get endpoint
        response = client.post("/api/v1/booking/1", json={"test": "data"})
        assert response.status_code == 405  # Method Not Allowed

    def test_content_type_validation(self, client, sample_booking_data):
        """Test API endpoints with different content types."""
        # Test create booking without JSON content type
        response = client.post(
            "/api/v1/booking",
            data=str(sample_booking_data),
            headers={"Content-Type": "text/plain"},
        )
        assert response.status_code == 422

        # Test extend booking without JSON content type
        response = client.patch(
            "/api/v1/booking/1/extend",
            data='{"additional_nights": 2}',
            headers={"Content-Type": "text/plain"},
        )
        assert response.status_code == 422

    def test_concurrent_booking_scenarios(self, client, fixed_date):
        """Test scenarios that might occur with concurrent requests."""
        unit_id = "CONCURRENT001"

        # Create multiple overlapping bookings for same unit with different guests
        # All bookings start on the same date to ensure overlap
        booking_requests = []
        for i in range(3):
            booking_data = {
                "guest_name": f"Concurrent Guest {i}",
                "unit_id": unit_id,
                "check_in_date": fixed_date.strftime("%Y-%m-%d"),  # Same start date
                "number_of_nights": 2,
            }
            booking_requests.append(booking_data)

        responses = []
        for booking_data in booking_requests:
            response = client.post("/api/v1/booking", json=booking_data)
            responses.append(response)

        # First booking should succeed
        assert responses[0].status_code == 201

        # Second booking should fail (overlaps with first - same dates)
        self.assert_error_response(responses[1], BookingConflictError)

        # Third booking should fail (overlaps with first - same dates)
        self.assert_error_response(responses[2], BookingConflictError)

    def test_large_data_values(self, client, fixed_date):
        """Test with large but valid data values."""
        # Test very long guest name (but within limit)
        long_name_data = {
            "guest_name": "A" * 100,  # Maximum allowed length
            "unit_id": "LONG001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 1,
        }
        response = client.post("/api/v1/booking", json=long_name_data)
        assert response.status_code == 201

        # Test very long unit ID (but within limit)
        long_unit_data = {
            "guest_name": "Long Unit Guest",
            "unit_id": "B" * 50,  # Maximum allowed length
            "check_in_date": (fixed_date + timedelta(days=1)).strftime("%Y-%m-%d"),
            "number_of_nights": 1,
        }
        response = client.post("/api/v1/booking", json=long_unit_data)
        assert response.status_code == 201

    def test_too_large_data_values(self, client, fixed_date):
        """Test with data values that exceed limits."""
        # Test guest name too long
        too_long_name_data = {
            "guest_name": "A" * 101,  # Exceeds maximum length
            "unit_id": "TOOLONG001",
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 1,
        }
        response = client.post("/api/v1/booking", json=too_long_name_data)
        assert response.status_code == 422

        # Test unit ID too long
        too_long_unit_data = {
            "guest_name": "Too Long Unit Guest",
            "unit_id": "B" * 51,  # Exceeds maximum length
            "check_in_date": fixed_date.strftime("%Y-%m-%d"),
            "number_of_nights": 1,
        }
        response = client.post("/api/v1/booking", json=too_long_unit_data)
        assert response.status_code == 422
