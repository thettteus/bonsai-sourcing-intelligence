# 0004 — UI toolchain, routing and styling

- **Status:** accepted
- **Date:** 2026-12-01

## Context

`docs/spec.md` §3 fixes React + TypeScript + Vite and asks for a lightweight, accessible styling approach without a component library. `docs/design.md` defines three top-level destinations (Imports, Catalog, Sourcing) and later needs deep links such as "catalog filtered to this import". Current Vitest and jsdom releases require Node 22.12 or newer; Node 20 reached end of life in April 2026.

## Decision

- **Runtime:** Node 24 LTS. `.nvmrc` at the repository root, `engines.node >= 24` in `ui/package.json`, and `engine-strict=true` in `ui/.npmrc` so `npm ci` fails immediately on an older Node. Docker and CI use the same major version.
- **Package manager:** npm, with `ui/package-lock.json` committed; `make install` runs `npm ci`.
- **Scaffold:** `create-vite` React + TypeScript template (Vite 8, TypeScript 7, oxlint). `strict` is enabled explicitly. `oxlint --deny-warnings` and `tsc -b` run in `make lint`.
- **Routing:** `react-router` in data mode. Routes live in `ui/src/routes.tsx` and are shared by the browser router and the in-memory router used in tests. `/` redirects to `/imports`; unknown paths show a not-found page with a link back. There is no dashboard home (`docs/design.md`).
- **Styling:** one plain CSS file with custom properties for colour, spacing (4/8px) and radius tokens. No CSS framework or component library.
- **Tests:** Vitest with jsdom and Testing Library (`@testing-library/react`, `user-event`, `jest-dom`). Tests query by role and accessible name.
- **Development:** the Vite dev server proxies `/api` to the Python app on port 8000 (ADR 0001).

## Alternatives considered

- **Stay on Node 20 with Vitest 4:** works today, but on an unsupported runtime and an older major of the test runner.
- **Hand-written router on the History API:** no dependency, but back/forward, query parameters, active-link state and focus handling would be our code to write and test.
- **Tailwind or a component library:** faster to start, but adds a build-time dependency or a design system surface that `docs/design.md` explicitly avoids.
- **ESLint instead of oxlint:** more plugins, more dependencies and slower; the template's oxlint covers the hooks and refresh rules the project needs.

## Consequences

- Contributors need Node 24 (`nvm use`); an older Node fails at install time with a clear message.
- UI formatting is not automated yet (no Prettier or oxfmt); revisit if style drift appears in review.
- `fsevents` install scripts are blocked by npm 11's default policy; this does not affect the build or tests.
- Revisit routing if the UI needs data loaders or code splitting beyond what data mode provides.
