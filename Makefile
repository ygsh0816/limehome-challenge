.PHONY: install test lint format docker-up docker-down docker-test clean

install:
	uv sync

test:
	uv run pytest app/tests/ -v

lint:
	uv run ruff check app/

format:
	uv run ruff format app/

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-test:
	docker-compose exec api python -m pytest app/tests/ -v

clean:
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +