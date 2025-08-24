# Booking Service

A robust FastAPI-based booking service implementing clean architecture principles for managing guest reservations across multiple units.

## Overview

This booking service handles the core business logic for a hospitality platform, ensuring guests can book units while preventing conflicts and maintaining data integrity. The system enforces business rules around booking conflicts, guest restrictions, and unit availability.

## Features

### Core Functionality
- ✅ **Create Bookings**: Full validation with business rule enforcement
- ✅ **Extend Bookings**: Allow guests to extend their stays when possible
- ✅ **Retrieve Bookings**: Get booking details by ID
- ✅ **Conflict Prevention**: Prevent overlapping bookings for the same unit
- ✅ **Guest Management**: Allow guests to book multiple units for non-overlapping dates
- ✅ **Date Validation**: Comprehensive date range overlap detection

### Business Rules Implemented
1. **Same Unit Rule**: A guest cannot book the same unit multiple times
2. **Temporal Exclusivity**: A guest cannot be in multiple units at overlapping times
3. **Unit Availability**: Units must be available for the requested date range
4. **Extension Validation**: Bookings can only be extended if no conflicts arise

### Technical Features
- ✅ **Clean Architecture**: Layered design with clear separation of concerns
- ✅ **Comprehensive Testing**: 69 tests covering unit, integration, and edge cases
- ✅ **Error Handling**: Standardized error responses with detailed context
- ✅ **Input Validation**: Pydantic schemas with field validation
- ✅ **Database Abstraction**: Repository pattern for data access
- ✅ **API Documentation**: Auto-generated OpenAPI/Swagger docs

## Quick Start

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- Docker & Docker Compose

### Installation

```bash
# Install uv (if not already installed)
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
make install

# Or with pip
pip install -e .

# Configure environment
cp .env.example .env
# Edit .env with your database configuration
```

### Development Setup

```bash
# Install dev dependencies
uv sync

# Configure environment
cp .env.example .env

# Start services
make docker-up

# Run tests
make test
```

## Configuration

The application uses environment variables for configuration. Copy `.env.example` to `.env` and modify as needed:

```bash
# Application Configuration
APP_NAME=Booking Service
APP_VERSION=1.0.0
DEBUG=false

# Database Configuration
DATABASE_URL=sqlite:///./bookings.db
DATABASE_ECHO=false

# Logging Configuration
LOG_LEVEL=INFO
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/api/v1/booking` | Create booking |
| GET | `/api/v1/booking/{id}` | Get booking |
| PATCH | `/api/v1/booking/{id}/extend` | Extend booking |


## Development

### Commands

```bash
make install     # Install dependencies
make test        # Run tests
make lint        # Run linter
make format      # Format code
make docker-up   # Start services
make docker-down # Stop services
make clean       # Clean cache files
```

### Testing

```bash
# All tests
make test

# Docker tests
make docker-test

# Unit tests only
uv run pytest app/tests/unit/ -v

# Integration tests only
uv run pytest app/tests/integration/ -v
```

### Code Quality

```bash
# Lint code
make lint

# Format code
make format

# Type checking
uv run mypy app/
```

## Architecture

This project implements **Clean Architecture** principles with a layered design that promotes maintainability, testability, and separation of concerns.

```
app/
├── core/              # Business Logic Layer (Domain)
│   ├── booking_service.py     # Use cases and business rules
│   ├── schemas.py             # Request/Response contracts
│   ├── exceptions.py          # Domain-specific exceptions
│   └── config.py              # Application configuration
├── primary/           # Interface Layer (Controllers)
│   └── booking_routes.py      # HTTP API endpoints
├── secondary/         # Infrastructure Layer (Data)
│   ├── booking_repository.py  # Data access abstraction
│   ├── models.py              # Database models (SQLAlchemy)
│   └── database_config.py     # Database configuration
└── tests/             # Test Suite
    ├── unit/          # Isolated business logic tests
    └── integration/   # End-to-end API tests
```

## API Documentation

### Interactive Documentation
Visit http://localhost:8000/docs for Swagger UI documentation with:
- **Live Testing**: Execute API calls directly from the browser
- **Schema Exploration**: Detailed request/response models
- **Error Examples**: Sample error responses for each endpoint

### API Design Principles
- **RESTful Design**: Standard HTTP methods and status codes
- **Consistent Responses**: Uniform JSON structure across endpoints
- **Descriptive Errors**: Detailed error messages with context

## Future Improvements

### High Priority 🔴
- [ ] **Security & Authentication**
  - Add JWT-based authentication system
  - Implement role-based authorization (guest, admin)
  - Add input sanitization and XSS protection
  - Implement rate limiting for API endpoints

- [ ] **Database Design**
  - Normalize schema with separate guests and units tables
  - Add foreign key constraints and proper indexes
  - Implement audit fields (created_at, updated_at, deleted_at)

- [ ] **Architecture Refactoring**
  - Implement domain models with rich business behavior
  - Add repository interfaces for better abstraction
  - Extract configuration constants from hardcoded values

### Medium Priority 🟡
- [ ] **Performance Optimization**
  - Add database indexes for date range queries
  - Implement caching layer (Redis)
  - Convert to async/await for database operations
  - Add connection pooling and query optimization
  - Implement batch operations for conflict checking

- [ ] **API Enhancements**
  - Add pagination for list endpoints
  - Implement filtering and sorting capabilities
  - Add API versioning strategy
  - Support for bulk operations

- [ ] **Testing & Quality**
  - Add performance/load testing
  - Increase test coverage for error scenarios

### Low Priority 🟢
- [ ] **Monitoring & Observability**
  - Add structured logging with correlation IDs
  - Implement metrics collection (Prometheus)
  - Add distributed tracing
  - Enhanced health checks with dependency status
  - Error tracking and alerting


