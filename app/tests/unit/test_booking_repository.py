"""
Unit tests for BookingRepository.
Tests data access logic with in-memory database.
"""

from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.secondary.booking_repository import BookingRepository
from app.secondary.database_config import Base


class TestBookingRepository:
    """Unit tests for booking repository."""

    @pytest.fixture(scope="function")
    def in_memory_db(self):
        """Create in-memory database for testing."""
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        SessionLocal = sessionmaker(bind=engine)
        session = SessionLocal()
        yield session
        session.close()

    @pytest.fixture
    def repository(self, in_memory_db):
        """Create repository instance."""
        return BookingRepository(in_memory_db)

    @pytest.fixture
    def booking_data(self):
        """Sample booking data."""
        return type(
            "BookingBase",
            (),
            {
                "guest_name": "John Doe",
                "unit_id": "101",
                "check_in_date": date(2023, 5, 21),
                "number_of_nights": 3,
            },
        )()

    def test_create_booking_success(self, repository, booking_data):
        """Test successful booking creation."""
        booking = repository.create_booking_simple(booking_data)

        assert booking.id is not None
        assert booking.guest_name == "John Doe"
        assert booking.unit_id == "101"
        assert booking.check_in_date == date(2023, 5, 21)
        assert booking.number_of_nights == 3

    def test_create_multiple_bookings(self, repository, booking_data):
        """Test creating multiple bookings (no business logic validation)."""
        # Create first booking
        booking1 = repository.create_booking_simple(booking_data)

        # Create another booking with same data (repository allows it)
        booking2 = repository.create_booking_simple(booking_data)

        assert booking1.id != booking2.id
        assert booking1.guest_name == booking2.guest_name

    def test_get_conflicting_bookings(self, repository, booking_data):
        """Test retrieving conflicting bookings for a date range."""
        # Create booking (May 21-24)
        booking = repository.create_booking_simple(booking_data)

        # Initially no conflicts for different unit
        conflicts = repository.get_conflicting_bookings("102", date(2023, 5, 21), 3)
        assert len(conflicts) == 0

        # Get conflicts for same unit
        conflicts = repository.get_conflicting_bookings("101", date(2023, 5, 21), 3)
        assert len(conflicts) == 1
        assert conflicts[0].id == booking.id

        # Test excluding specific booking
        conflicts = repository.get_conflicting_bookings(
            "101", date(2023, 5, 21), 3, exclude_booking_id=booking.id
        )
        assert len(conflicts) == 0

    def test_get_booking_success(self, repository, booking_data):
        """Test successful booking retrieval."""
        created_booking = repository.create_booking_simple(booking_data)
        retrieved_booking = repository.get_booking(created_booking.id)

        assert retrieved_booking is not None
        assert retrieved_booking.id == created_booking.id
        assert retrieved_booking.guest_name == "John Doe"

    def test_get_booking_not_found(self, repository):
        """Test booking retrieval when booking doesn't exist."""
        booking = repository.get_booking(999)
        assert booking is None

    def test_update_booking_nights_success(self, repository, booking_data):
        """Test successful booking nights update."""
        # Create booking
        booking = repository.create_booking_simple(booking_data)

        # Update nights
        updated_booking = repository.update_booking_nights(booking.id, 5)

        assert updated_booking.number_of_nights == 5
        assert updated_booking.id == booking.id

    def test_update_booking_nights_not_found(self, repository):
        """Test updating non-existent booking."""
        result = repository.update_booking_nights(999, 5)
        assert result is None

    def test_get_bookings_by_unit(self, repository, booking_data):
        """Test retrieving bookings by unit."""
        # Create booking
        repository.create_booking_simple(booking_data)

        bookings = repository.get_bookings_by_unit("101")
        assert len(bookings) == 1
        assert bookings[0].unit_id == "101"

    def test_get_bookings_by_guest(self, repository, booking_data):
        """Test retrieving bookings by guest."""
        # Create booking
        repository.create_booking_simple(booking_data)

        bookings = repository.get_bookings_by_guest("John Doe")
        assert len(bookings) == 1
        assert bookings[0].guest_name == "John Doe"
