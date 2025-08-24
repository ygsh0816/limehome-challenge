from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import ValidationError

from .core.config import get_settings
from .core.exception_handlers import (
    booking_service_exception_handler,
    generic_exception_handler,
    validation_exception_handler,
)
from .core.exceptions import BookingServiceException
from .core.logging import setup_logging
from .primary.booking_routes import router
from .secondary.database_config import create_tables

# Load environment variables from .env file
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    settings = get_settings()
    setup_logging(settings.log_level)
    create_tables()
    yield
    # Shutdown
    pass


app = FastAPI(
    title="Booking Service API",
    description="A modular booking service with clean architecture",
    version="1.0.0",
    lifespan=lifespan,
)

# Register exception handlers
app.add_exception_handler(BookingServiceException, booking_service_exception_handler)
app.add_exception_handler(ValidationError, validation_exception_handler)
app.add_exception_handler(Exception, generic_exception_handler)

# Include routers
app.include_router(router)


@app.get("/")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Booking service is running"}
