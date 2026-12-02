# 0003 — Python toolchain and developer commands

- **Status:** accepted
- **Date:** 2026-12-01

## Context

`docs/spec.md` §3 fixes Python 3.12, uv, FastAPI, Pydantic v2 and pytest, but leaves lint, type checking, configuration loading, the ASGI server and the test HTTP client open. `AGENTS.md` asks for few dependencies and for `make test` as the single test entry point.

## Decision

- **Python version:** `requires-python = ">=3.12,<3.13"` in `pyproject.toml`; uv downloads and manages the interpreter. No `.python-version` file, because pyenv also reads it and breaks the `uv` shim when 3.12 is not installed in pyenv.
- **Packaging:** `src/` layout, `uv_build` backend, `uv.lock` committed; `make install` runs `uv sync --locked`.
- **Runtime:** `fastapi` and `uvicorn` (the ASGI server; not listed in the spec but required to serve FastAPI).
- **Development:** `pytest`; `ruff` for lint and formatting (line length 100, rules `E W F I B UP`); `httpx2` as the transport for FastAPI's `TestClient` (Starlette deprecates `httpx` for this; `httpx2` is a separate package and does not pull in `httpx`).
- **No static type checker for now.** Type hints are still written.
- **Configuration:** a plain Pydantic model populated from `os.environ`; no `pydantic-settings`. Introduced when the first setting (`DATABASE_URL`) is needed.
- **Commands:** `make install`, `make lint`, `make fmt`, `make test`, `make dev-api`.

## Alternatives considered

- **mypy or pyright now:** useful, but adds configuration and friction before there is domain code to protect. Can be added later without rework because hints are already present.
- **pydantic-settings:** `.env` loading and env parsing for free, at the cost of another dependency for a handful of settings.
- **black + isort + flake8:** three tools where `ruff` covers all three.

## Consequences

- One fast tool for lint and formatting; reproducible installs from the lock file.
- Type errors are caught only by tests and review until a type checker is added.
- Revisit type checking when `domain` and `solver` contracts land (Stage 1 and Stage 3), where it pays off most.
