"""
Pytest configuration and shared fixtures.
"""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.secondary.database_config import Base, get_db

# Test database configuration
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override database dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session")
def test_app():
    """Create test application with database override."""
    app.dependency_overrides[get_db] = override_get_db
    return app


@pytest.fixture(scope="function")
def test_db():
    """Create clean database for each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(test_app, test_db):
    """Create test client with clean database."""
    return TestClient(test_app)


@pytest.fixture
def fixed_date():
    """Provide a fixed date for consistent testing."""
    return date(2023, 5, 21)


@pytest.fixture
def sample_booking_data(fixed_date):
    """Sample booking data for tests."""
    return {
        "guest_name": "John Doe",
        "unit_id": "101",
        "check_in_date": fixed_date.strftime("%Y-%m-%d"),
        "number_of_nights": 3,
    }


@pytest.fixture
def overlapping_booking_data(fixed_date):
    """Overlapping booking data for conflict tests."""
    return {
        "guest_name": "Jane Smith",
        "unit_id": "101",
        "check_in_date": (fixed_date + timedelta(days=1)).strftime("%Y-%m-%d"),
        "number_of_nights": 2,
    }


@pytest.fixture
def non_overlapping_booking_data(fixed_date):
    """Non-overlapping booking data for success tests."""
    return {
        "guest_name": "Bob Wilson",
        "unit_id": "101",
        "check_in_date": (fixed_date + timedelta(days=4)).strftime("%Y-%m-%d"),
        "number_of_nights": 2,
    }
