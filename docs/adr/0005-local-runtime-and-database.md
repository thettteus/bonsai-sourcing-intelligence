# 0005 — Local runtime, migrations and test database

- **Status:** proposed
- **Date:** 2026-12-01

## Context

`docs/spec.md` §3 and §8 require Docker Compose with two services (application and PostgreSQL), one application image serving UI and API from the same origin, a database health check, migrations, and `make test` with explicit database prerequisites. Database tests must not touch demo data.

## Decision

- **Image:** multi-stage `Dockerfile`: Node 24 builds the UI; Python 3.12 slim runs the app with uv-installed dependencies as a non-root user. The image sets `UI_DIST_DIR`, so the API serves `/assets/*` from the build and answers every other non-`/api` GET with `index.html` (SPA fallback). Unknown `/api/*` paths stay 404.
- **Compose:** `db` (PostgreSQL 17, `pg_isready` health check, named volume) and `app` (starts after `db` is healthy). Ports bind to `127.0.0.1` only. The default password is a non-secret local value, overridable through `.env`.
- **Migrations:** Alembic, scripts in `src/bonsai/db/migrations`, URL only from `DATABASE_URL`. The app container runs `alembic upgrade head` before starting uvicorn (single container; see the `shortcut:` note in the `Dockerfile`).
- **Readiness:** `GET /api/health` runs `SELECT 1`; it returns 503 with `database: unavailable` when the database does not answer. Snapshot availability is added when snapshots exist.
- **Test database:** a separate `bonsai_test` database in the same container, created by `docker/db-init` on first volume creation. `make test` starts `db` and sets `TEST_DATABASE_URL`; tests that need it skip with a visible reason when it is unset (plain `pytest`).

## Alternatives considered

- **testcontainers:** a fresh PostgreSQL per run, but adds a dependency and slows every run; the Compose database is already required for the demo.
- **SQLite for tests:** faster, but differs from PostgreSQL in constraints and transactions, which is what Stage 2 publication tests must exercise.
- **Separate migration container or manual `alembic upgrade`:** cleaner for multiple app replicas, unnecessary for one container and a reproducible demo.

## Consequences

- `make test` needs Docker running. CI uses the same targets.
- `docker/db-init` runs only on a fresh volume; an existing volume needs `docker compose down -v` to get `bonsai_test`.
- Tests share one test database; isolation between tests (transactions or truncation) is added with the first tables.
- Files placed in the UI build root other than `index.html` (for example a favicon) are not served until the fallback learns about them.
