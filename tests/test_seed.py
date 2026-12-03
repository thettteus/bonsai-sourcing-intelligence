"""Demo master data: 4 fictional suppliers and 15 canonical SKUs, idempotent (Stage 1)."""

import re

from sqlalchemy import Connection, text

from bonsai.db.seed import CONTAINER_SIZE_ALIASES, PLANT_ALIASES, seed

TABLES = [
    "suppliers",
    "container_sizes",
    "container_size_aliases",
    "plants",
    "plant_aliases",
    "products",
]


def counts(db: Connection) -> dict[str, int]:
    return {t: db.execute(text(f"SELECT count(*) FROM {t}")).scalar_one() for t in TABLES}


def test_seed_creates_four_suppliers_and_fifteen_skus(db: Connection) -> None:
    seed(db)

    assert counts(db)["suppliers"] == 4
    assert counts(db)["products"] == 15


def test_seed_twice_inserts_nothing_the_second_time(db: Connection) -> None:
    first = seed(db)
    after_first = counts(db)

    second = seed(db)

    assert first == after_first
    assert second == dict.fromkeys(TABLES, 0)
    assert counts(db) == after_first


def test_seed_keeps_existing_rows_unchanged(db: Connection) -> None:
    seed(db)
    db.execute(text("UPDATE suppliers SET freight_cents = 1 WHERE id = 'mossgate'"))

    seed(db)

    freight = db.execute(text("SELECT freight_cents FROM suppliers WHERE id = 'mossgate'"))
    assert freight.scalar_one() == 1


def test_seed_does_not_create_offers(db: Connection) -> None:
    seed(db)

    assert db.execute(text("SELECT count(*) FROM offers")).scalar_one() == 0


def test_every_plant_and_size_has_an_alias_and_every_plant_a_product(db: Connection) -> None:
    seed(db)

    orphans = db.execute(
        text(
            "SELECT 'plant without alias', id FROM plants"
            " WHERE id NOT IN (SELECT plant_id FROM plant_aliases)"
            " UNION ALL SELECT 'plant without product', id FROM plants"
            " WHERE id NOT IN (SELECT plant_id FROM products)"
            " UNION ALL SELECT 'size without alias', id FROM container_sizes"
            " WHERE id NOT IN (SELECT container_size_id FROM container_size_aliases)"
        )
    ).all()
    assert orphans == []


def test_aliases_are_written_in_normalized_form() -> None:
    # ADR 0006: lowercase ASCII, no punctuation, single spaces.
    normalized = re.compile(r"^[a-z0-9]+( [a-z0-9]+)*$")
    aliases = [row["alias"] for row in PLANT_ALIASES + CONTAINER_SIZE_ALIASES]

    assert [a for a in aliases if not normalized.match(a)] == []
