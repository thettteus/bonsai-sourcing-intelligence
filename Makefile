.PHONY: install install-api install-ui lint lint-api lint-ui fmt test test-api test-ui dev-api dev-ui db-up seed up down

# Optional local overrides (see .env.example); defaults match compose.yaml.
-include .env
DATABASE_URL ?= postgresql+psycopg://bonsai:bonsai@127.0.0.1:5432/bonsai
TEST_DATABASE_URL ?= postgresql+psycopg://bonsai:bonsai@127.0.0.1:5432/bonsai_test
export DATABASE_URL TEST_DATABASE_URL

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

test-api: db-up
	uv run pytest

test-ui:
	npm --prefix ui test

dev-api:
	uv run uvicorn bonsai.api.app:create_app --factory --reload --port 8000

dev-ui:
	npm --prefix ui run dev

db-up:
	docker compose up -d --wait db

# Migrate, then add the fictional master data; safe to repeat.
seed: db-up
	uv run alembic upgrade head
	uv run python -m bonsai.db.seed

up:
	docker compose up --build -d --wait

down:
	docker compose down
