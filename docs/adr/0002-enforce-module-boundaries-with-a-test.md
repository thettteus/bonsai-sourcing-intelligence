# 0002 — Enforce `domain` and `solver` boundaries with an import test

- **Status:** accepted
- **Date:** 2026-12-01

## Context

`docs/spec.md` §3 states that `domain` and `solver` do not depend on HTTP, persistence or UI, and the README states that `solver` has no I/O: `api` loads a snapshot through `catalog` and passes it in. A rule that lives only in prose erodes silently, especially with generated code in the loop.

## Decision

`tests/test_boundaries.py` parses every module in `bonsai.domain` and `bonsai.solver` with `ast` (no import side effects), resolves relative imports and fails on:

- third-party HTTP or persistence packages: `fastapi`, `starlette`, `uvicorn`, `httpx`, `httpx2`, `sqlalchemy`, `psycopg`, `alembic`;
- internal packages outside the allowed set:
  - `bonsai.domain` may import only `bonsai.domain`;
  - `bonsai.solver` may import only `bonsai.domain` and `bonsai.solver`.

Standard library, `pydantic`, `polars` and `ortools` are allowed. The checker has its own tests so it cannot pass vacuously while the packages are empty. The test runs in `make test`.

## Alternatives considered

- **import-linter:** declarative and more complete, but a new dependency for two rules.
- **Code review only:** no automated signal; drifts over time.
- **Runtime check (import the package, inspect `sys.modules`):** executes module code and picks up transitive imports of allowed libraries, producing noise.

## Consequences

- A forbidden import fails CI with the file and the offending name.
- Dynamic imports (`importlib.import_module`) are not detected; they should not appear in these packages anyway.
- The forbidden list must grow when a new HTTP or persistence library is added to the project.
- Revisit, or switch to import-linter, if boundaries are needed for more packages (for example `pipeline` vs `api`).
