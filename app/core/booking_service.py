"""
Booking service layer.
Handles business use cases and coordinates between business logic and data access.
"""

import datetime

from sqlalchemy.orm import Session

from ..secondary.booking_repository import BookingRepository
from .exceptions import BookingConflictError, BookingNotFoundError
from .schemas import BookingCreateRequest, BookingResponse


class BookingService:
    """Service for booking use cases."""

    def __init__(self, db: Session):
        self.db = db
        self.repository = BookingRepository(db)

    async def create_booking(
        self, booking_data: BookingCreateRequest
    ) -> BookingResponse:
        """Create a new booking."""
        # Business logic: validate booking rules (raises exceptions if invalid)
        self._can_create_booking(booking_data)

        # Create booking through repository
        db_booking = self.repository.create_booking_simple(booking_data)

        return BookingResponse(
            id=db_booking.id,
            guest_name=db_booking.guest_name,
            unit_id=db_booking.unit_id,
            check_in_date=str(db_booking.check_in_date),
            number_of_nights=db_booking.number_of_nights,
        )

    async def get_booking(self, booking_id: int) -> BookingResponse:
        """Get a booking by ID."""
        booking = self.repository.get_booking(booking_id)
        if booking is None:
            raise BookingNotFoundError(f"Booking with ID {booking_id} not found")

        return BookingResponse(
            id=booking.id,
            guest_name=booking.guest_name,
            unit_id=booking.unit_id,
            check_in_date=str(booking.check_in_date),
            number_of_nights=booking.number_of_nights,
        )

    async def extend_booking(
        self, booking_id: int, additional_nights: int
    ) -> BookingResponse:
        """Extend an existing booking."""
        # Get current booking
        existing_booking = self.repository.get_booking(booking_id)
        if not existing_booking:
            raise BookingNotFoundError(f"Booking with ID {booking_id} not found")

        # Business logic: validate extension
        if not self._can_extend_booking(existing_booking, additional_nights):
            raise BookingConflictError("Cannot extend booking due to conflicts")

        # Update booking through repository
        new_nights = existing_booking.number_of_nights + additional_nights
        updated_booking = self.repository.update_booking_nights(booking_id, new_nights)

        if not updated_booking:
            raise BookingNotFoundError(f"Failed to update booking with ID {booking_id}")

        return BookingResponse(
            id=updated_booking.id,
            guest_name=updated_booking.guest_name,
            unit_id=updated_booking.unit_id,
            check_in_date=str(updated_booking.check_in_date),
            number_of_nights=updated_booking.number_of_nights,
        )

    def _can_create_booking(self, booking_data: BookingCreateRequest) -> None:
        """
        Business rule: Check if booking can be created.
        Raises:
            BookingConflictError: If booking cannot be created due to business rules
        """
        # Check guest-specific rules
        self._validate_guest_booking_rules(booking_data)

        # Check unit availability
        self._validate_unit_availability(booking_data)

    def _validate_guest_booking_rules(self, booking_data: BookingCreateRequest) -> None:
        """
        Validate business rules related to guest bookings.
        Raises:
            BookingConflictError: If guest booking rules are violated
        """
        existing_guest_bookings = self.repository.get_bookings_by_guest(
            booking_data.guest_name
        )

        if not existing_guest_bookings:
            return

        new_date_range = self._calculate_date_range(
            booking_data.check_in_date, booking_data.number_of_nights
        )

        for existing_booking in existing_guest_bookings:
            # Rule 1: Same guest cannot book the same unit multiple times
            self._check_duplicate_unit_booking(booking_data, existing_booking)

            # Rule 2: Same guest cannot be in multiple units at overlapping times
            self._check_guest_booking_overlap(
                booking_data, existing_booking, new_date_range
            )

    def _validate_unit_availability(self, booking_data: BookingCreateRequest) -> None:
        """
        Validate that the unit is available for the requested dates.
        Raises:
            BookingConflictError: If unit is not available for the requested dates
        """
        if not self._is_unit_available_for_dates(
            booking_data.unit_id,
            booking_data.check_in_date,
            booking_data.number_of_nights,
        ):
            raise BookingConflictError(
                "For the given check-in date, the unit is already occupied",
                {
                    "unit_id": booking_data.unit_id,
                    "check_in_date": str(booking_data.check_in_date),
                    "number_of_nights": booking_data.number_of_nights,
                },
            )

    def _calculate_date_range(
        self, check_in_date: datetime.date, number_of_nights: int
    ) -> tuple[datetime.date, datetime.date]:
        """Calculate start and end dates for a booking."""
        start_date = check_in_date
        end_date = start_date + datetime.timedelta(days=number_of_nights)
        return start_date, end_date

    def _check_duplicate_unit_booking(
        self, booking_data: BookingCreateRequest, existing_booking
    ) -> None:
        """
        Check if guest is trying to book the same unit multiple times.
        Raises:
            BookingConflictError: If guest tries to book the same unit multiple times
        """
        if existing_booking.unit_id == booking_data.unit_id:
            raise BookingConflictError(
                "The given guest name cannot book the same unit multiple times",
                {
                    "guest_name": booking_data.guest_name,
                    "unit_id": booking_data.unit_id,
                    "existing_booking_id": existing_booking.id,
                },
            )

    def _check_guest_booking_overlap(
        self,
        booking_data: BookingCreateRequest,
        existing_booking,
        new_date_range: tuple[datetime.date, datetime.date],
    ) -> None:
        """
        Check if new booking overlaps with existing guest booking.
        Raises:
            BookingConflictError: If new booking overlaps with existing guest booking
        """
        new_start, new_end = new_date_range
        existing_date_range = self._calculate_date_range(
            existing_booking.check_in_date, existing_booking.number_of_nights
        )
        existing_start, existing_end = existing_date_range

        # Check for date overlap: new_start < existing_end AND existing_start < new_end
        if self._dates_overlap(new_start, new_end, existing_start, existing_end):
            raise BookingConflictError(
                "The same guest cannot be in multiple units at the same time",
                {
                    "guest_name": booking_data.guest_name,
                    "requested_unit_id": booking_data.unit_id,
                    "requested_dates": f"{new_start} to {new_end}",
                    "conflicting_unit_id": existing_booking.unit_id,
                    "conflicting_dates": f"{existing_start} to {existing_end}",
                    "existing_booking_id": existing_booking.id,
                },
            )

    def _dates_overlap(
        self,
        start1: datetime.date,
        end1: datetime.date,
        start2: datetime.date,
        end2: datetime.date,
    ) -> bool:
        """Check if two date ranges overlap."""
        return start1 < end2 and start2 < end1

    def _is_unit_available_for_dates(
        self, unit_id: str, check_in_date: datetime.date, number_of_nights: int
    ) -> bool:
        """Business logic: Check if unit is available for the given date range."""
        new_checkout = check_in_date + datetime.timedelta(days=number_of_nights)

        existing_bookings = self.repository.get_bookings_by_unit(unit_id)

        for existing in existing_bookings:
            existing_checkout = existing.check_in_date + datetime.timedelta(
                days=existing.number_of_nights
            )

            # Check for overlap: new_start < existing_end AND existing_start < new_end
            if (
                check_in_date < existing_checkout
                and existing.check_in_date < new_checkout
            ):
                return False

        return True

    def _can_extend_booking(self, booking, additional_nights: int) -> bool:
        """Business rule: Check if booking can be extended."""
        if additional_nights <= 0:
            return False

        current_checkout = booking.check_in_date + datetime.timedelta(
            days=booking.number_of_nights
        )
        new_checkout = current_checkout + datetime.timedelta(days=additional_nights)

        # Get other bookings for the same unit (excluding current booking)
        other_bookings = self.repository.get_conflicting_bookings(
            booking.unit_id,
            current_checkout,
            additional_nights,
            exclude_booking_id=booking.id,
        )

        for other in other_bookings:
            other_checkout = other.check_in_date + datetime.timedelta(
                days=other.number_of_nights
            )

            # Check if extension period overlaps with other bookings
            if current_checkout < other_checkout and other.check_in_date < new_checkout:
                return False

        return True
