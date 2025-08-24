"""
Request and Response schemas for use cases.
These objects define the contract between the web layer and use case services.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BookingCreateRequest(BaseModel):
    """Schema for creating a booking."""

    guest_name: str = Field(..., min_length=1, max_length=100)
    unit_id: str = Field(..., min_length=1, max_length=50)
    check_in_date: date = Field(...)
    number_of_nights: int = Field(..., gt=0, le=365)

    @field_validator("guest_name")
    @classmethod
    def validate_guest_name(cls, v):
        return v.strip()

    @field_validator("unit_id")
    @classmethod
    def validate_unit_id(cls, v):
        return v.strip()


class BookingExtensionRequest(BaseModel):
    """Schema for extending a booking."""

    additional_nights: int = Field(..., gt=0, le=365)


class BookingResponse(BaseModel):
    """Response schema for booking operations."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    guest_name: str
    unit_id: str
    check_in_date: str
    number_of_nights: int
