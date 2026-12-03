# 0011 — Demo master data seed

- **Status:** proposed
- **Date:** 2026-12-02

## Context

`docs/implementation-plan.md` Stage 1 asks for 4 fictional suppliers and 15 canonical SKUs, with a repeatable seed. `docs/spec.md` §4 says supplier files never create products, so master data must exist before any offers import. ADR 0006 leaves alias normalization to application code.

## Decision

- **Content:** `src/bonsai/db/seed.py` holds the fictional suppliers, 5 container sizes (1, 3, 5, 7, 15 gal), 10 plants and 15 products as Python data. Offers are not seeded; they arrive through an offers import.
- **Run:** `make seed` runs the migrations, then inserts the seed in one transaction. It inserts missing rows only (`ON CONFLICT DO NOTHING`), so a rerun adds nothing and never overwrites a row that changed later.
- **Aliases are stored already normalized** (lowercase ASCII, no punctuation, single spaces), so the matcher can compare normalized input to stored aliases without normalizing the table.

## Alternatives considered

- **Upsert (`DO UPDATE`):** keeps the database in step with the seed file, but would overwrite supplier data changed after seeding.
- **Alembic data migration:** runs automatically, but mixes demo data into schema history and into the test database.
- **Aliases stored as written (`#3`, `3G`):** more readable, but every lookup must normalize both sides, and two aliases can collide only after normalization.

## Consequences

- Changing the seed file does not change an already seeded database; reset with `docker compose down -v`.
- When the maintainer implements normalization, a test should assert `normalize(alias) == alias` for every seeded alias.
- `make up` does not seed yet; the demo flow (Stage 6) decides when the seed runs.
