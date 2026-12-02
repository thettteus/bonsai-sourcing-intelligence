# 0010 — Catalog schema and where import rows live

- **Status:** proposed
- **Date:** 2026-12-01

## Context

`docs/spec.md` §4 asks for schema and constraints before implementation, PostgreSQL as the operational source with the active snapshot pointer, and Parquet as the versioned pipeline artifacts. ADRs 0006–0009 fix the business rules the schema must hold.

## Decision

- **Tables** (`src/bonsai/db/tables.py`, migration `0001`): `suppliers`, `container_sizes`, `container_size_aliases`, `plants`, `plant_aliases`, `products`, `offers`, `imports`, `dataset_snapshots`, `catalog_state`.
- **Rules held by the database:** USD only; non-negative freight, lead time and stock; positive price; slug and SKU formats; one plant per (botanical name, cultivar) with a missing cultivar treated as a value; one product per (plant, container size); one alias maps to exactly one plant or size; one current offer per (supplier, SKU); known import states; a committed import has a supplier, a snapshot and a commit time; one snapshot per content hash; exactly one `catalog_state` row.
- **Aliases point to plants, not SKUs:** a name identifies the plant and the container size comes from its own column; the SKU follows from both.
- **`offers` is the current published catalog.** Immutable versions are Parquet snapshots referenced by `dataset_snapshots`; quotes read the pinned snapshot.
- **Import rows live only in Parquet** (Bronze, Silver, rejections) on the artifacts volume, read with Polars for previews. PostgreSQL keeps one `imports` row with mapping, context and summary.
- **`catalog_state`** holds the active snapshot pointer and is the row a publish locks (`SELECT … FOR UPDATE`) to serialize publishes.
- Tables and migration are kept in sync by a test (`compare_metadata`); CHECK constraints are covered by explicit rejection tests instead.

## Alternatives considered

- **`import_rows` table in PostgreSQL:** easier filtering and paging, but duplicates Bronze and Silver and grows with every preview.
- **Aliases pointing to SKUs:** one alias per size per plant, so every new container size multiplies the alias list.
- **`is_active` flag on snapshots:** needs a partial unique index and gives publishes no single row to lock.

## Consequences

- Invalid master data or offers fail at the database even if application code has a bug.
- Previews depend on the artifacts volume (added to Compose in Stage 2).
- Normalization of alias text is application logic (ADR 0006); the database only checks aliases are non-empty and unique.
