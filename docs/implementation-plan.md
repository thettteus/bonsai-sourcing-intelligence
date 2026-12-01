# Bonsai — implementation & review plan

## Working agreement

Use `AGENTS.md` for ownership and stop conditions; `docs/spec.md` for domain, architecture and acceptance; `docs/design.md` for interaction design; `docs/adr/` for recorded decisions. No automatic commits. The maintainer reviews diffs visually and owns critical implementation. One stage can have several small approved slices; no stage silently rolls into the next. Every feature lands with its tests, and every gate below implies `make test` passes with those tests included. Use this document as a plan, not a command to implement everything at once.

Time-box optional polish; the following is a sequence, not a schedule. Aim for a working vertical slice early and reserve time for manual verification.

## Stage 0 — align and scaffold

- Agent: propose exact initial file tree, dependency list, tooling, migration approach and app/UI skeleton; after approval create the minimum uv project, lint/test tooling, Vite React TS, Docker Compose skeleton, PostgreSQL health check, `.env.example`, `Makefile` targets and a CI workflow that runs `make test` on pull requests.
- Human: approve domain boundaries and database stack. Review first diff and startup locally. No optimization code or complex UI yet.
- Gate: clean install, test harness executes, app and DB can start, UI shell renders. Report limitations if `make demo` is not functional yet.

## Stage 1 — domain, persistence and fixtures

- Human: define product identity, commercial unit, price rounding, stock semantics, supplier update and conflict rules; review schema, constraints and snapshot publication plan. Approve illustrative currency and fixture assumptions. Record each decision as an ADR.
- Agent: scaffold migrations, persistence helpers, seed 4 fictional suppliers and 15 canonical SKUs; generate deterministic messy CSV, XLSX and JSON offers (differing headers, delimiters/decimals, nested rows, name variants, pack units, duplicates, bad price, missing stock, unknown name/unit). Keep a tiny clean fixture too. No real supplier data.
- Gate: migrations run from empty DB, repeated seed is idempotent, seeded data visible via a DB query, fixture data is inspectable.

## Stage 2 — intelligent importer and Medallion

- Agent: scaffold parser adapters, sampled mapping suggestions, import and catalog read endpoints, and compact import UI. Prepare pipeline stage interfaces, rejection records, manifest tooling and fixture test harness. Build one offer flow end to end before adding entity breadth.
- Human: implement core canonicalization, unit/money validation, ambiguity acceptance and dedupe; decide explicit observation timestamp and conflicting update behavior; review transactional publish and snapshot pinning. Implement or explicitly delegate only approved publication details. Supply independent expected test outcomes.
- Agent: integrate the reviewed rules into Bronze/Silver/Gold and PostgreSQL publication, real preview/commit UI, catalog view. Test cancel, failure, stale revision, idempotency, preservation of unrelated suppliers and same-version rerun. Provide a minimal import fixture with an exception that can be corrected by remapping or explicitly excluded.
- Gate: real upload → mapping → review → publish → persisted catalog; rerun produces consistent content version and no duplicate offers. Catalog view and the loaded snapshot agree. Never treat rejected records as accepted.

## Stage 3 — experiment to production

- Agent: after approval create `research/sourcing_experiment.ipynb` using small fictional data and documenting assumptions; scaffold typed solver inputs/results, test modules and TODOs. Do not provide oracle values unless requested.
- Human: explain formulation and derive by hand the three tiny cases (freight consolidation, stock split, deadline shortage); write expected values before running solver. Implement precheck, greedy baseline, CP-SAT model and independent verifier.
- Agent: review formulation, run approved tests, report counterexamples and help integrate typed outputs. Add integration/property-style checks against independent expectations.
- Gate: valid solution meets all constraints; proven optimum <= feasible greedy; infeasibility is distinct from timeout; verifier catches intentional corruption.

## Stage 4 — API and integration

- Agent: quote route/schema scaffolding, config/logging, API test harness and real HTTP client wiring.
- Human: implement quote orchestration and validation, pin a published snapshot, invoke the solver, verify result and assemble statuses/cost comparisons. Review concurrency, timeout and error semantics.
- Gate: API tests + curl happy path, invalid input, unknown SKU, shortage, no ready snapshot, and timeout with and without a solution (`FEASIBLE` / `TIMEOUT_NO_SOLUTION`). The solver still has no dependency on the API.

## Stage 5 — product UX & scenario exploration

- Agent: implement the three screens in `docs/design.md`, real data integration, clean accessible visual style, debounced scenarios and loading/error/empty states, with component tests for those states and for stale-response handling. Catalog and import must use persisted state. Reuse simple components; no design system project.
- Human: approve layout and interaction by eye, verify actual allocation and cost math against API. Decide what polish is worth the time; keep importer and sourcing experience the priority.
- Gate: real upload to quote workflow with a changed supplier recommendation or cost upon scenario adjustment; reset works; no stale result overwrite. No fake UI success or client-only alternative solver.

## Stage 6 — delivery & demo

- Agent: finish Docker/Make targets, README scaffolding, reproducible setup, integration checks and demo fixture; run actual checks and report results.
- Human: run the demo from a clean checkout; write design trade-offs, model limits and what would change in production.
- Gate: `make demo` starts app + DB, `make test` runs intended suites with explicit DB prerequisites if any, and data persists after restart.

## Demo walkthrough

1. **Import:** upload messy data; correct a mapping, handle one exception, confirm and see published counts.
2. **Catalog:** inspect offers, stock and provenance; reload to confirm persistence.
3. **Sourcing:** quote a multi-SKU request, compare solver and baseline, adjust freight or demand and see the change.
4. **Failure:** reduce the deadline or increase demand to get shortages.

## Scope cut order

Cut saved mapping presets, import history polish, additional entity import types beyond offers, row editing beyond remapping/exclusion, advanced filters, optional quote history, additional scenario controls, and decorative motion. If necessary keep XLSX as a follow-up after CSV/JSON. Preserve one truly intelligent import flow, persisted catalog, Medallion lineage, validated solver, interactive scenario, error states, tests and minimal visual quality. Do not add cloud or infrastructure to compensate for incomplete core product.

## Agent kickoff prompt

> Read AGENTS.md and the documents in docs/. Do not write code yet. Give me a concise architecture summary, identify assumptions and any decisions that require my approval, and propose only the first small Stage 0 change with files, acceptance criteria and the human-owned tasks. Wait for my approval. After each approved change run relevant checks, explain the diff, and ask me to review it before proceeding. Do not commit automatically. Stop and ask me to implement critical business rules, solver logic and quote orchestration when those gates arrive.
