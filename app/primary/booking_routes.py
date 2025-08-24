"""
Web routes for booking operations.
Handles HTTP requests and responses for booking-related endpoints.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from ..core.booking_service import BookingService
from ..core.error_schemas import ErrorResponse
from ..core.schemas import (
    BookingCreateRequest,
    BookingExtensionRequest,
    BookingResponse,
)
from ..secondary.database_config import get_db

router = APIRouter(prefix="/api/v1", tags=["bookings"])


@router.post(
    "/booking",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
    responses={
        409: {"model": ErrorResponse, "description": "Booking conflict"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def create_booking(
    booking_data: BookingCreateRequest, db: Session = Depends(get_db)
):
    """Create a new booking"""
    service = BookingService(db)
    booking = await service.create_booking(booking_data)
    return booking


@router.get(
    "/booking/{booking_id}",
    response_model=BookingResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Booking not found"},
    },
)
async def get_booking(booking_id: int, db: Session = Depends(get_db)):
    """Get a booking by ID"""
    service = BookingService(db)
    booking = await service.get_booking(booking_id)
    return booking


@router.patch(
    "/booking/{booking_id}/extend",
    response_model=BookingResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Booking not found"},
        409: {"model": ErrorResponse, "description": "Extension conflict"},
        422: {"model": ErrorResponse, "description": "Validation error"},
    },
)
async def extend_booking(
    booking_id: int,
    extension_data: BookingExtensionRequest,
    db: Session = Depends(get_db),
):
    """Extend an existing booking"""
    service = BookingService(db)
    booking = await service.extend_booking(booking_id, extension_data.additional_nights)
    return booking
