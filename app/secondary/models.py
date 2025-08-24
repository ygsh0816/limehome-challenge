"""
SQLAlchemy ORM models for data persistence.
Defines the database schema and table structures.
"""

from sqlalchemy import Column, Date, Integer, String

from .database_config import Base


class Booking(Base):
    """Booking model representing a guest's reservation for a unit."""

    __tablename__ = "booking"

    id = Column(Integer, primary_key=True, index=True)
    guest_name = Column(String, nullable=False, index=True)
    unit_id = Column(String, nullable=False, index=True)
    check_in_date = Column(Date, nullable=False, index=True)
    number_of_nights = Column(Integer, nullable=False)

    def __repr__(self):
        return (
            f"<Booking(id={self.id}, guest='{self.guest_name}', "
            f"unit='{self.unit_id}', check_in={self.check_in_date}, "
            f"nights={self.number_of_nights})>"
        )
