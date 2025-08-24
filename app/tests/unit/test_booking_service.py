"""
Unit tests for BookingService.
Tests business logic in isolation with mocked dependencies.
"""

from datetime import date
from unittest.mock import Mock

import pytest

from app.core.booking_service import BookingService
from app.core.exceptions import BookingConflictError, BookingNotFoundError
from app.core.schemas import BookingCreateRequest, BookingResponse


class TestBookingService:
    """Unit tests for booking service business logic."""

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        return Mock()

    @pytest.fixture
    def service(self, mock_db):
        """Create service instance with mocked dependencies."""
        return BookingService(mock_db)

    @pytest.fixture
    def booking_request(self):
        """Sample booking request."""
        return BookingCreateRequest(
            guest_name="John Doe",
            unit_id="101",
            check_in_date=date(2023, 5, 21),
            number_of_nights=3,
        )

    @pytest.fixture
    def mock_db_booking(self):
        """Mock database booking object."""
        mock_booking = Mock()
        mock_booking.id = 1
        mock_booking.guest_name = "John Doe"
        mock_booking.unit_id = "101"
        mock_booking.check_in_date = date(2023, 5, 21)
        mock_booking.number_of_nights = 3
        return mock_booking

    @pytest.mark.asyncio
    async def test_create_booking_success(
        self, service, booking_request, mock_db_booking, monkeypatch
    ):
        """Test successful booking creation."""
        # Mock repository methods
        mock_get_guest = Mock(return_value=[])  # No existing bookings
        mock_get_unit_bookings = Mock(return_value=[])  # No existing bookings for unit
        mock_create = Mock(return_value=mock_db_booking)

        monkeypatch.setattr(service.repository, "get_bookings_by_guest", mock_get_guest)
        monkeypatch.setattr(
            service.repository, "get_bookings_by_unit", mock_get_unit_bookings
        )
        monkeypatch.setattr(service.repository, "create_booking_simple", mock_create)

        result = await service.create_booking(booking_request)

        assert isinstance(result, BookingResponse)
        assert result.id == 1
        assert result.guest_name == "John Doe"
        assert result.unit_id == "101"
        assert result.check_in_date == "2023-05-21"
        assert result.number_of_nights == 3
        mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_booking_conflict(self, service, booking_request, monkeypatch):
        """Test booking creation with conflict due to overlapping dates."""
        # Mock existing booking for same guest with overlapping dates
        existing_booking = Mock()
        existing_booking.unit_id = "102"  # Different unit
        existing_booking.check_in_date = date(
            2023, 5, 22
        )  # Overlaps with booking_request (2023-05-21 for 3 nights)
        existing_booking.number_of_nights = 2
        existing_booking.id = 999

        mock_get_guest = Mock(return_value=[existing_booking])

        monkeypatch.setattr(service.repository, "get_bookings_by_guest", mock_get_guest)

        with pytest.raises(
            BookingConflictError, match="same guest cannot be in multiple units"
        ):
            await service.create_booking(booking_request)

    @pytest.mark.asyncio
    async def test_create_booking_non_overlapping_dates(
        self, service, booking_request, mock_db_booking, monkeypatch
    ):
        """Test booking creation with non-overlapping dates (should succeed)."""
        # Mock existing booking for same guest with non-overlapping dates
        existing_booking = Mock()
        existing_booking.unit_id = "102"  # Different unit
        existing_booking.check_in_date = date(
            2023, 6, 1
        )  # After booking_request ends (2023-05-21 + 3 nights = 2023-05-24)
        existing_booking.number_of_nights = 2
        existing_booking.id = 999

        mock_get_guest = Mock(return_value=[existing_booking])
        mock_get_unit_bookings = Mock(return_value=[])  # No existing bookings for unit
        mock_create = Mock(return_value=mock_db_booking)

        monkeypatch.setattr(service.repository, "get_bookings_by_guest", mock_get_guest)
        monkeypatch.setattr(
            service.repository, "get_bookings_by_unit", mock_get_unit_bookings
        )
        monkeypatch.setattr(service.repository, "create_booking_simple", mock_create)

        # Should succeed because dates don't overlap
        result = await service.create_booking(booking_request)
        assert isinstance(result, BookingResponse)
        mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_booking_success(self, service, mock_db_booking, monkeypatch):
        """Test successful booking retrieval."""
        mock_get = Mock(return_value=mock_db_booking)
        monkeypatch.setattr(service.repository, "get_booking", mock_get)

        result = await service.get_booking(1)

        assert isinstance(result, BookingResponse)
        assert result.id == 1
        assert result.guest_name == "John Doe"
        mock_get.assert_called_once_with(1)

    @pytest.mark.asyncio
    async def test_get_booking_not_found(self, service, monkeypatch):
        """Test booking retrieval when booking doesn't exist."""
        mock_get = Mock(return_value=None)
        monkeypatch.setattr(service.repository, "get_booking", mock_get)

        with pytest.raises(BookingNotFoundError, match="Booking with ID 999 not found"):
            await service.get_booking(999)

    @pytest.mark.asyncio
    async def test_extend_booking_success(self, service, mock_db_booking, monkeypatch):
        """Test successful booking extension."""
        # Mock existing booking
        mock_get = Mock(return_value=mock_db_booking)
        mock_get_conflicting = Mock(return_value=[])  # No conflicting bookings

        # Mock updated booking
        updated_booking = Mock()
        updated_booking.id = 1
        updated_booking.guest_name = "John Doe"
        updated_booking.unit_id = "101"
        updated_booking.check_in_date = date(2023, 5, 21)
        updated_booking.number_of_nights = 5  # 3 + 2

        mock_update = Mock(return_value=updated_booking)

        monkeypatch.setattr(service.repository, "get_booking", mock_get)
        monkeypatch.setattr(
            service.repository, "get_conflicting_bookings", mock_get_conflicting
        )
        monkeypatch.setattr(service.repository, "update_booking_nights", mock_update)

        result = await service.extend_booking(1, 2)

        assert isinstance(result, BookingResponse)
        assert result.number_of_nights == 5
        mock_update.assert_called_once_with(1, 5)

    @pytest.mark.asyncio
    async def test_extend_booking_conflict(self, service, mock_db_booking, monkeypatch):
        """Test booking extension with conflict."""
        # Mock existing booking
        mock_get = Mock(return_value=mock_db_booking)

        # Mock conflicting booking that would prevent extension
        conflicting_booking = Mock()
        conflicting_booking.check_in_date = date(
            2023, 5, 25
        )  # Would conflict with extension
        conflicting_booking.number_of_nights = 2
        mock_get_conflicting = Mock(return_value=[conflicting_booking])

        monkeypatch.setattr(service.repository, "get_booking", mock_get)
        monkeypatch.setattr(
            service.repository, "get_conflicting_bookings", mock_get_conflicting
        )

        with pytest.raises(BookingConflictError, match="Cannot extend booking"):
            await service.extend_booking(1, 2)

    @pytest.mark.asyncio
    async def test_extend_booking_not_found(self, service, monkeypatch):
        """Test extending non-existent booking."""
        mock_get = Mock(return_value=None)
        monkeypatch.setattr(service.repository, "get_booking", mock_get)

        with pytest.raises(BookingNotFoundError, match="Booking with ID 999 not found"):
            await service.extend_booking(999, 2)
