"""
Application configuration management.
Centralized configuration with environment variable support.
"""

import os


class Settings:
    """Application settings with environment variable support."""

    def __init__(self):
        # Application
        self.app_name = os.getenv("APP_NAME", "Booking Service")
        self.app_version = os.getenv("APP_VERSION", "1.0.0")
        self.debug = os.getenv("DEBUG", "false").lower() == "true"

        # Database
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///./bookings.db")
        self.database_echo = os.getenv("DATABASE_ECHO", "false").lower() == "true"

        # API
        self.api_v1_prefix = "/api/v1"
        self.cors_origins = ["*"]

        # Logging
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.log_format = os.getenv(
            "LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )


def get_settings():
    """Get application settings."""
    return Settings()
