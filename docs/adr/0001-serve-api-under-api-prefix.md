# 0001 — Serve the HTTP API under `/api`

- **Status:** accepted
- **Date:** 2026-12-01

## Context

`docs/spec.md` §3 requires one application image that serves the UI and the API from the same origin. §7 originally proposed unprefixed API paths (`/health`, `/catalog/products`, `/imports/preview`, `/quote`). The UI's three top-level destinations (`docs/design.md`) map naturally to client routes `/imports`, `/catalog` and `/sourcing`. Without a prefix, `/catalog/...` and `/imports/...` are ambiguous between a UI route (served by the SPA fallback) and an API route, and a browser reload on a deep UI link could hit the API.

## Decision

Every HTTP API route, including health and the OpenAPI documents, is mounted under `/api` (`API_PREFIX` in `src/bonsai/api/app.py`): `/api/health`, `/api/catalog/...`, `/api/imports/...`, `/api/quote`, `/api/docs`, `/api/openapi.json`. No API route is served at an unprefixed path. All other paths belong to the UI.

Testable: `GET /api/health` returns 200; `GET /health`, `GET /docs` and `GET /openapi.json` return 404 (`tests/test_health.py`).

## Alternatives considered

- **Unprefixed API, UI under `/app/...`:** keeps §7 as written but gives the product a less natural URL and still leaves `/` and unknown paths to resolve.
- **Unprefixed API with careful route ordering:** works until a UI route and an API route share a path segment; fragile and hard to review.
- **Separate origins/ports in production:** contradicts the same-origin, single-image requirement and adds CORS configuration.

## Consequences

- One rule for the static-file fallback: anything outside `/api` serves the SPA.
- The Vite dev server proxies only `/api` to the Python app during local development.
- `docs/spec.md` §7 paths must gain the `/api` prefix once this ADR is accepted.
- Revisit if the API is ever served from a separate host.
