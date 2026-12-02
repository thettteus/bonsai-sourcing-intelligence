.PHONY: install install-api install-ui lint lint-api lint-ui fmt test test-api test-ui dev-api dev-ui

install: install-api install-ui

install-api:
	uv sync --locked

install-ui:
	npm --prefix ui ci

lint: lint-api lint-ui

lint-api:
	uv run ruff check .
	uv run ruff format --check .

lint-ui:
	npm --prefix ui run lint
	npm --prefix ui run typecheck

fmt:
	uv run ruff check --fix .
	uv run ruff format .

test: test-api test-ui

test-api:
	uv run pytest

test-ui:
	npm --prefix ui test

dev-api:
	uv run uvicorn bonsai.api.app:create_app --factory --reload --port 8000

dev-ui:
	npm --prefix ui run dev
