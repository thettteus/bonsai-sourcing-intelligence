# Bonsai — Sourcing Intelligence

## 1. Product thesis

Bonsai is a small procurement decision intelligence application for a fictional wholesale nursery sourcing operation. A landscape contractor needs specific plants, quantities and a delivery deadline. A sourcing specialist receives heterogeneous supplier catalogs, reconciles product identities, and chooses a feasible combination of suppliers. Lowest unit price is not necessarily lowest landed acquisition cost because freight is charged per supplier used, stock is limited and deadlines matter.

Bonsai turns fragmented supplier data into a validated catalog and optimized, explainable sourcing recommendations. It is a decision-support tool: a human reviews the output; it does not place orders. The three visible experiences are **Imports**, **Catalog**, and **Sourcing**. The user should understand the result without understanding mathematical optimization.

### Problem context and limits

Wholesale plant sourcing commonly involves two hard problems: consolidating heterogeneous supplier catalogs, and choosing a combination of suppliers that minimizes landed cost. Bonsai explores a simplified version of both on fictional data. The importer is built for this domain only; no generic import framework is intended.

## 2. Scope and non-goals

Deliver one polished vertical slice: upload a messy supplier file → suggest mapping → resolve exceptions → publish validated data → browse persisted offers → create a request → optimize → explore parameters → review explanation and cost breakdown. Everything shown comes from persisted data and the real solver; nothing is mocked.

Out of scope: marketplace, checkout, purchase-order execution, demand forecasting, dynamic routing, quality scoring, supplier capacity beyond inventory, substitutions, geographic freight estimates, authentication, multi-tenancy, cloud deployment, Kafka, Kubernetes, Airflow, MLflow, generic importer SDK, separate services, production-scale ingestion. No LLM dependency is required for V1: deterministic semantic aliases and sample inference are sufficient. If an optional AI mapping provider is later approved, only suggestions may come from it; never invent missing values or auto-publish uncertain matches.

## 3. Stack and boundaries

- Python 3.12, uv, Polars, Parquet, OR-Tools CP-SAT, FastAPI, Pydantic v2, pytest, PostgreSQL. Use SQLAlchemy 2 + psycopg and a minimal migration mechanism (Alembic is the proposed default). XLSX via openpyxl if needed; avoid unnecessary dependencies.
- React + TypeScript + Vite. Choose a lightweight accessible styling approach; no sprawling component library or design system project. The design constraints are in `docs/design.md`.
- Docker Compose: two services, application and PostgreSQL. One application image (multi-stage UI build + Python runtime); app serves UI and API same-origin. Persistent database and artifact volume. No worker container. Local dev may run UI and API separately.
- Application is a modular monolith. `imports`, `pipeline`, `catalog`, `solver` and `api` stay distinct modules, not separate deployables. `domain` and `solver` do not depend on HTTP, persistence or UI. Keep DB transactions short and never hold one open while solving.

Data flow (details in sections 5 and 6):

```mermaid
flowchart TB
    subgraph importflow["Import flow"]
        direction LR
        upload["Upload file"] --> bronze["Bronze<br/>raw file + parsed rows"]
        bronze --> mapping["Column mapping<br/>suggested, user corrects"]
        mapping --> silver["Silver<br/>valid offers + rejected rows"]
        silver --> confirm["User reviews<br/>and confirms"]
        confirm --> gold["Gold<br/>eligible offers + manifest"]
        gold --> publish["Publish<br/>one DB transaction"]
    end

    publish --> pg[("PostgreSQL<br/>catalog + active snapshot")]
    gold --> artifacts[("Parquet snapshot files")]

    subgraph quoteflow["Quote flow"]
        direction LR
        request["Quote request"] --> load["Load snapshot<br/>(active or requested version)"]
        load --> precheck{"Enough stock<br/>within deadline?"}
        precheck -- no --> infeasible["INFEASIBLE<br/>shortages per SKU"]
        precheck -- yes --> optimize["Optimizer<br/>(CP-SAT, time-limited)"]
        precheck -- yes --> baseline["Baseline<br/>(cheapest unit price)"]
        optimize -- no solution in time --> timeout["TIMEOUT_NO_SOLUTION"]
        optimize -- solution --> verify{"Verifier:<br/>all constraints hold?"}
        verify -- no --> error["Internal error (500)<br/>never shown as a quote"]
        verify -- yes --> solved["OPTIMAL or FEASIBLE<br/>allocation + costs"]
        baseline --> compare["Savings vs baseline<br/>(only if baseline is feasible)"]
        solved --> compare
    end

    infeasible --> response(["Quote response<br/>status, snapshot version, timing"])
    timeout --> response
    compare --> response

    pg --> load
    artifacts --> load
```

Repository layout (proposed; finalized in Stage 0):

```text
AGENTS.md  README.md
.github/           # pull request template, CI workflow
docs/              # spec, design, implementation plan, adr/
src/bonsai/
  domain/          # entities, value types, business rules
  imports/         # file readers, mapping suggestions, preview
  pipeline/        # bronze, silver, gold, snapshot publication
  catalog/         # catalog queries, snapshot loading
  solver/          # precheck, CP-SAT model, baseline, verifier
  api/             # app, schemas, routes, quote orchestration
  db/              # tables, migrations, sessions
  config.py
research/sourcing_experiment.ipynb
scripts/make_raw.py  # generates the messy supplier fixture files
fixtures/          # small reproducible fictional files
ui/
tests/             # unit, pipeline, solver, API, persistence
Makefile Dockerfile compose.yaml .env.example .gitignore
```

## 4. Domain and persistence

Minimum entities:

| Entity           | Essential fields / rules                                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Supplier         | id, name, currency (single demo currency), fixed freight in cents, lead time in days; stable identity                                     |
| Product          | id/SKU, botanical name, optional cultivar, container size, commercial unit; distinct specifications are not automatically interchangeable |
| Offer            | supplier, product, unit price cents, stock units, observed_at, import provenance; unique active offer per supplier/product                |
| Import           | id, entity type, source filename/hash, state, mapping, counts/rejections, timestamps, supplier context when relevant                      |
| Dataset snapshot | immutable version, artifact reference, counts, publication state/time, provenance                                                         |
| Quote            | request/result (optional persistence after core works); snapshot and model version must be included in result                             |

PostgreSQL is the operational source for the catalog and published snapshot pointer. Parquet files are durable, versioned pipeline artifacts, not a competing mutable database. Keep raw file + original rows/provenance. Define schema and constraints before implementation. Use a single demo currency (USD by default, configurable only if explicitly approved); do not silently mix currencies. All money used by the solver is integer cents. Stock and demand are integer sellable units. Fixed freight and lead time are simplified supplier-level assumptions; explain that actual logistics is more complex.

Import suppliers/products through the same simple UI when practical; V1 must fully support offers (the demo-critical flow). Supplier/product imports can use the same entity-specific screens and deterministic mapping/validation, without a generic engine. Seed master data to make the offer demo reproducible. Purchase requests are entered in Sourcing; importing them is a stretch goal, not a V1 requirement.

## 5. Intelligent import and Medallion pipeline

### User workflow

1. Drop CSV, XLSX or JSON; choose/confirm entity and supplier context if ambiguous. Detect header, delimiter, decimal conventions and candidate field types from samples. JSON may use simple arrays or a known nested offers path; XLSX V1 supports one chosen worksheet and explicit header row when needed. No arbitrary spreadsheet/JSON interpretation guarantee.
2. Suggest column-to-field mappings using exact names, normalized aliases, types and sampled values. Mark ambiguous/unmapped required fields; allow correction with searchable selectors. Show why a suggestion was made in simple terms. Do not treat heuristic scores as calibrated probabilities.
3. Preview original and normalized rows. Show ready/warning/rejected counts; review only exceptions by default. Unknown product specifications, invalid money, missing stock, unknown units and malformed records receive specific reasons. Explicitly show any excluded rows and their effect. Do not silently coerce invalid data.
4. Confirm import. Only after explicit confirmation publish valid rows; invalid rows may be excluded with a visible summary and a conscious choice, or corrected and revalidated first. Required unresolved mappings block confirmation. Retain raw input and rejection details for traceability. Cancelled/failed preview must not change active catalog.
5. Show completion summary and a link to the actual catalog, filtered to this import. A remembered mapping for a supplier + header signature is optional only after core works.

### Pipeline mechanics

- **Bronze:** immutable original upload (content hash) + parsed row representation preserving strings, source file, sheet/path, row number and ingest timestamp. Preserve raw bytes separately; do not imply parquet reproduces formatting. Parser errors are visible. No formula evaluation or execution of file content.
- **Silver:** canonical offers with supplier_id, sku, unit_price_cents, stock_units, observed_at, provenance. Normalize aliases and units using explicit rules, not fuzzy matching alone. Use `Decimal` at money parsing boundary and an approved rounding convention. Reject invalid/negative money, missing/negative stock, unknown products/units, malformed values. Distinguish zero stock (valid but not eligible) from missing stock. Deduplicate supplier/SKU by most recent observed_at, then a documented deterministic tie-breaker. Preserve rejected and dropped duplicate rows with reasons. Never use time of import as a hidden replacement for missing observation dates: require explicit context or reject.
- **Gold:** eligible offers joined to supplier master data, including price, stock, freight, lead time, observed_at; keep canonical product/SKU context. Exclude zero stock. Produce sorted immutable parquet and manifest with counts, rejection reasons and content hash. Hash a canonical serialization including all solver-relevant fields and deterministic schema/version; exclude ingestion timestamps that vary on rerun. Do not hash parquet bytes. Quote input snapshots may be referenced by hash and schema version.
- **Publish:** prepare and validate artifact before updating PostgreSQL. In one DB transaction upsert validated offers, record import status/snapshot metadata and switch active snapshot pointer. Ensure the candidate snapshot represents the complete new catalog, not merely the uploaded supplier slice; preserve unrelated suppliers and offers. Serialize/guard competing publishes (single-process demo acceptable with documented DB locking/transaction guard). If artifact preparation or transaction fails, active pointer and visible catalog remain unchanged. Unreferenced staged files may be cleaned later; document that filesystem and DB cannot share an atomic transaction. Load optimizer data by pinned snapshot ID, not a mutable shared file. Re-import same content/mapping/context is idempotent; a changed mapping can create a new import; a repeated equivalent Gold dataset keeps the same content version.
- **Offer updates:** explicit upsert semantics. Omitted products in a partial file do not imply zero stock; full replacement feeds are out of scope unless specified. Older offers cannot overwrite newer observations. Do not silently merge conflicting records with equal timestamps across imports; use a documented policy and surface ambiguity. One file cannot accidentally alter unrelated supplier inventory.

Safety and operations: bound upload bytes/rows, reject unsupported file types, do not trust filename paths, cap nested/expanded XLSX/JSON parsing, use temporary files safely, validate type/encoding, avoid logging raw values unnecessarily. Local demo defaults can be modest (e.g. 10 MiB / 10k rows, explicitly configurable). No public exposure assumed. Log stage, request/import ID, version, counts, duration and error category; do not log secrets.

## 6. Optimization model and industrialization

Research notebook: an experimental model on fictional data, used to explore the formulation before the production implementation. See `AGENTS.md` for ownership.

Inputs: structured demand `{sku: positive integer qty}`, deadline_days >= 0, pinned published snapshot, bounded solve time, optional scenario overrides for eligible suppliers' freight (nonnegative integer cents). Overrides do not mutate catalog data. Reject duplicate request SKU lines or explicitly aggregate them; choose one rule before implementation. Reject unknown SKUs, unknown suppliers in overrides, empty demand and invalid values. Use only offers whose lead time meets deadline. No product substitution, split-pack restrictions or route planning in V1: all offers normalized to independently purchasable each units; fixtures must respect this assumption.

Mathematical formulation (integer linear model implemented with CP-SAT, not a classical LP solver):

- `x[s,k]` integer quantity sourced from supplier s for SKU k, bounded by eligible stock.
- `y[s]` binary supplier-used indicator.
- For each SKU, `sum_s x[s,k] = demand[k]`.
- For each eligible offer, `x[s,k] <= stock[s,k] * y[s]`. Ensure `y[s]` is active iff at least one unit is allocated (including zero freight cases).
- Objective: minimize `sum(price[s,k] * x[s,k]) + sum(freight[s] * y[s])`.
- Precheck available stock by SKU after deadline and enabled-supplier filtering; return shortages if insufficient. With these simplified constraints this precheck is sufficient for existence of a feasible allocation; additional future constraints could change that. Validate solver outputs independently from model internals.

Baseline: per SKU, buy from cheapest eligible unit prices until demand met, charging each used supplier's freight once. Deterministic tie-break by supplier ID. Same input, deadline, availability, overrides and stock constraints as optimizer. If baseline is unavailable/infeasible, do not report savings against it. A time-limited feasible solver incumbent may be worse than baseline; never claim guaranteed improvement or clamp negative savings. Show baseline separately and label cheaper feasible option appropriately. Only claim mathematical optimality when proven.

Result status: `OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `TIMEOUT_NO_SOLUTION`, and explicit error for invalid solver model/unexpected failure. Distinguish UNKNOWN/no incumbent from infeasibility; classify timeout only when consistent with configured solve behavior. Include allocation, product/freight/total cost, valid baseline total, savings (baseline minus solution), savings_pct (nullable if baseline zero/missing), best bound and relative gap when meaningful, elapsed solver time, snapshot version and model version. Verify allocation meets demand, stock, deadline, supplier activation, costs, and nonnegative/integer bounds independently. A failed verification is an internal error; never display it as a valid quote.

Configure one solver worker and fixed seed for reproducible small fixtures; wall-clock-limited results may still vary. Time limit default and maximum bounded (proposed 2s default, 10s maximum); document that latency includes more than solver time.

## 7. API contract (proposed; finalize before implementing)

All API routes are served under `/api`; every other path belongs to the UI (ADR 0001).

- `GET /api/health` — application readiness, DB and active snapshot availability/version. Distinguish liveness/readiness if needed.
- `GET /api/catalog/products`, `GET /api/catalog/suppliers`, `GET /api/catalog/offers` — paginated/filterable persisted data, source freshness and snapshot version; use stable IDs.
- `POST /api/imports/preview` — multipart file and entity/supplier context; returns import ID, inferred mappings, bounded row preview and review state. No active catalog mutation.
- `POST /api/imports/{id}/validate` — corrected mappings/context, returns validated preview/counts/rejections; revisions must be tied to the exact reviewed input.
- `POST /api/imports/{id}/commit` — explicitly approved revision, publish once idempotently; return counts/version. Reject stale/unvalidated revision. `GET /api/imports/{id}` may expose state/summary.
- `POST /api/quote` — items, deadline_days, time_limit_s, optional supplier freight overrides and optional pinned input_version (the snapshot version). Returns request_id, input_version, model_version, status, allocation, totals, baseline, savings, shortages, gap and timing. Pin one immutable snapshot per request; if a supplied version cannot be resolved, return a clear conflict/error rather than silently switching data.
- Validation failures 422, unsupported/oversized uploads 4xx, absent ready dataset 503, stale revision/version conflict 409. All solver statuses (`OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `TIMEOUT_NO_SOLUTION`) use HTTP 200; failed verification and unexpected failures use 500. Never disclose stack traces to the UI.

Use synchronous bounded solve work off the async event loop (e.g. synchronous route/threadpool) with limited concurrent calls; avoid unbounded solve queues. For interactive scenarios, debounce UI requests, ignore stale responses by request sequence, and allow reset. Start with one solve at a time client-side plus latest pending state; aborting an HTTP request does not guarantee server solver cancellation. No WebSocket or background-job framework for V1.

## 8. Acceptance criteria

- Demo startup from clean checkout: documented `make demo` / Docker Compose with DB health check, migrations, deterministic demo seed/import, persistent volumes; repeat without duplicate data. No secrets required for local demo.
- Real upload with imperfect headers; correct at least one mapping/rejected row; explicit import; refresh and verify persisted catalog; no publication on cancel/failure; show pipeline manifest/provenance.
- Quote a multi-SKU order with freight trade-off; real valid solver result and same-constraints baseline. Change freight, demand or deadline, see updated recommendation; demonstrate infeasibility by increasing demand or reducing deadline. Explain why supplier selection changes from the cost breakdown.
- Tests: every feature has automated tests. Minimum coverage: rejection fixtures, money/unit conversions and ambiguity, dedupe, idempotence and unchanged unrelated offers, transactional publication failure, snapshot consistency, three hand-computed solver cases (freight consolidation, stock split, deadline shortage), independent verifier rejects corrupted solution, optimal <= feasible baseline for proven-optimal cases, API validation/status, stale import revision and UI error/loading states. Do not depend on wall-clock timing for brittle tests; test timeout status mapping via a controlled boundary if practical.
- Documentation: quickstart, architecture, data lineage, model assumptions and ADRs.
