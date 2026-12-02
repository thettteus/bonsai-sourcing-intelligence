.PHONY: install lint fmt test dev-api

install:
	uv sync --locked

lint:
	uv run ruff check .
	uv run ruff format --check .

fmt:
	uv run ruff check --fix .
	uv run ruff format .

test:
	uv run pytest

dev-api:
	uv run uvicorn bonsai.api.app:create_app --factory --reload --port 8000
