"""
Booking repository for data access operations.
Handles database operations and some data-related business logic.
"""

import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from ..core.schemas import BookingCreateRequest
from .models import Booking


class BookingRepository:
    """Repository for booking data access operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_booking_simple(self, booking_data: BookingCreateRequest) -> Booking:
        """Create a new booking."""
        db_booking = Booking(
            guest_name=booking_data.guest_name,
            unit_id=booking_data.unit_id,
            check_in_date=booking_data.check_in_date,
            number_of_nights=booking_data.number_of_nights,
        )

        self.db.add(db_booking)
        self.db.commit()
        self.db.refresh(db_booking)
        return db_booking

    def get_booking(self, booking_id: int) -> Optional[Booking]:
        """Get a booking by ID."""
        return self.db.query(Booking).filter(Booking.id == booking_id).first()

    def update_booking_nights(
        self, booking_id: int, new_nights: int
    ) -> Optional[Booking]:
        """Update the number of nights for a booking."""
        booking = self.get_booking(booking_id)
        if not booking:
            return None

        booking.number_of_nights = new_nights
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def get_bookings_by_unit(self, unit_id: str) -> List[Booking]:
        """Get all bookings for a specific unit."""
        return self.db.query(Booking).filter(Booking.unit_id == unit_id).all()

    def get_bookings_by_guest(self, guest_name: str) -> List[Booking]:
        """Get all bookings for a specific guest."""
        return self.db.query(Booking).filter(Booking.guest_name == guest_name).all()

    def get_conflicting_bookings(
        self,
        unit_id: str,
        check_in_date: datetime.date,
        number_of_nights: int,
        exclude_booking_id: Optional[int] = None,
    ) -> List[Booking]:
        """Get bookings that conflict with the given date range for a unit."""
        query = self.db.query(Booking).filter(Booking.unit_id == unit_id)

        if exclude_booking_id:
            query = query.filter(Booking.id != exclude_booking_id)

        return query.all()
