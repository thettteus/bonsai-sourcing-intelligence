"""The database itself rejects data that breaks the catalog rules (ADRs 0006-0009)."""

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from bonsai.db.tables import metadata

HASH_A = "a" * 64
HASH_B = "b" * 64

VALID_CATALOG = [
    "INSERT INTO suppliers (id, name, freight_cents, lead_time_days)"
    " VALUES ('north', 'North Nursery', 10000, 3)",
    "INSERT INTO container_sizes (id, label) VALUES ('3gal', '3 gal')",
    "INSERT INTO container_size_aliases (alias, container_size_id) VALUES ('#3', '3gal')",
    "INSERT INTO plants (id, botanical_name, cultivar)"
    " VALUES ('acer-palmatum-bloodgood', 'Acer palmatum', 'Bloodgood')",
    "INSERT INTO plants (id, botanical_name) VALUES ('acer-palmatum', 'Acer palmatum')",
    "INSERT INTO plant_aliases (alias, plant_id)"
    " VALUES ('japanese maple bloodgood', 'acer-palmatum-bloodgood')",
    "INSERT INTO products (sku, plant_id, container_size_id)"
    " VALUES ('ACPA-BLOODGOOD-3G', 'acer-palmatum-bloodgood', '3gal')",
    "INSERT INTO dataset_snapshots (id, content_hash, schema_version, artifact_path, offer_count)"
    f" VALUES (1, '{HASH_A}', 1, 'gold/{HASH_A}.parquet', 1)",
    "INSERT INTO imports (id, entity_type, supplier_id, source_filename, content_sha256, state)"
    f" VALUES (1, 'offers', 'north', 'north.csv', '{HASH_B}', 'previewed')",
    "INSERT INTO offers"
    " (supplier_id, sku, unit_price_cents, stock_units, observed_on, import_id, source_row)"
    " VALUES ('north', 'ACPA-BLOODGOOD-3G', 1250, 0, '2026-11-30', 1, 2)",
]


def insert_valid_catalog(db: Connection) -> None:
    for statement in VALID_CATALOG:
        db.execute(text(statement))


def test_valid_catalog_rows_are_accepted(db: Connection) -> None:
    insert_valid_catalog(db)

    assert db.execute(text("SELECT count(*) FROM offers")).scalar_one() == 1


def test_committed_import_with_supplier_snapshot_and_time_is_accepted(db: Connection) -> None:
    insert_valid_catalog(db)

    db.execute(
        text("UPDATE imports SET state = 'committed', snapshot_id = 1, committed_at = now()")
    )

    assert db.execute(text("SELECT state FROM imports")).scalar_one() == "committed"


def test_catalog_state_starts_as_one_row_without_active_snapshot(db: Connection) -> None:
    rows = db.execute(text("SELECT id, active_snapshot_id FROM catalog_state")).all()

    assert rows == [(True, None)]


@pytest.mark.parametrize(
    ("statement", "constraint"),
    [
        (
            "INSERT INTO suppliers (id, name, currency, freight_cents, lead_time_days)"
            " VALUES ('south', 'South', 'EUR', 0, 0)",
            "ck_suppliers_currency_usd",
        ),
        (
            "INSERT INTO suppliers (id, name, freight_cents, lead_time_days)"
            " VALUES ('south', 'South', -1, 0)",
            "ck_suppliers_freight_nonnegative",
        ),
        (
            "INSERT INTO suppliers (id, name, freight_cents, lead_time_days)"
            " VALUES ('south', 'South', 0, -1)",
            "ck_suppliers_lead_time_nonnegative",
        ),
        (
            "INSERT INTO suppliers (id, name, freight_cents, lead_time_days)"
            " VALUES ('South Nursery', 'South', 0, 0)",
            "ck_suppliers_id_slug",
        ),
        (
            "INSERT INTO suppliers (id, name, freight_cents, lead_time_days)"
            " VALUES ('north-2', 'North Nursery', 0, 0)",
            "uq_suppliers_name",
        ),
        (
            "INSERT INTO plants (id, botanical_name) VALUES ('acer-palmatum-2', 'Acer palmatum')",
            "uq_plants_botanical_name_cultivar",
        ),
        (
            "INSERT INTO plants (id, botanical_name, cultivar)"
            " VALUES ('acer-palmatum-x', 'Acer palmatum', '')",
            "ck_plants_cultivar_not_empty",
        ),
        (
            "INSERT INTO plant_aliases (alias, plant_id) VALUES ('red maple', 'no-such-plant')",
            "fk_plant_aliases_plant_id",
        ),
        (
            "INSERT INTO plant_aliases (alias, plant_id)"
            " VALUES ('japanese maple bloodgood', 'acer-palmatum')",
            "pk_plant_aliases",
        ),
        (
            "INSERT INTO container_size_aliases (alias, container_size_id) VALUES ('5g', '5gal')",
            "fk_container_size_aliases_container_size_id",
        ),
        (
            "INSERT INTO products (sku, plant_id, container_size_id)"
            " VALUES ('ACPA-BLOODGOOD-3GAL', 'acer-palmatum-bloodgood', '3gal')",
            "uq_products_plant_id_container_size_id",
        ),
        (
            "INSERT INTO products (sku, plant_id, container_size_id)"
            " VALUES ('acpa-3g', 'acer-palmatum', '3gal')",
            "ck_products_sku_format",
        ),
        (
            "UPDATE offers SET unit_price_cents = 0",
            "ck_offers_price_positive",
        ),
        (
            "UPDATE offers SET stock_units = -1",
            "ck_offers_stock_nonnegative",
        ),
        (
            "INSERT INTO offers"
            " (supplier_id, sku, unit_price_cents, stock_units, observed_on, import_id, source_row)"
            " VALUES ('north', 'ACPA-BLOODGOOD-3G', 999, 5, '2026-12-01', 1, 3)",
            "pk_offers",
        ),
        (
            "INSERT INTO offers"
            " (supplier_id, sku, unit_price_cents, stock_units, observed_on, import_id, source_row)"
            " VALUES ('north', 'NO-SUCH-SKU', 999, 5, '2026-12-01', 1, 3)",
            "fk_offers_sku",
        ),
        (
            "UPDATE imports SET state = 'published'",
            "ck_imports_state_known",
        ),
        (
            "UPDATE imports SET entity_type = 'products'",
            "ck_imports_entity_type_offers",
        ),
        (
            "UPDATE imports SET content_sha256 = 'not-a-hash'",
            "ck_imports_content_sha256",
        ),
        (
            "UPDATE imports SET state = 'committed', committed_at = now()",
            "ck_imports_committed_is_complete",
        ),
        (
            "INSERT INTO dataset_snapshots"
            " (id, content_hash, schema_version, artifact_path, offer_count)"
            f" VALUES (2, '{HASH_A}', 1, 'gold/again.parquet', 1)",
            "uq_dataset_snapshots_content_hash",
        ),
        (
            "INSERT INTO dataset_snapshots"
            " (id, content_hash, schema_version, artifact_path, offer_count)"
            " VALUES (2, 'ABC', 1, 'gold/x.parquet', 1)",
            "ck_dataset_snapshots_content_hash_sha256",
        ),
        (
            "INSERT INTO catalog_state (id) VALUES (false)",
            "ck_catalog_state_single_row",
        ),
        (
            "INSERT INTO catalog_state (id) VALUES (true)",
            "pk_catalog_state",
        ),
    ],
)
def test_database_rejects_invalid_rows(db: Connection, statement: str, constraint: str) -> None:
    insert_valid_catalog(db)

    with pytest.raises(IntegrityError) as error:
        db.execute(text(statement))

    assert error.value.orig.diag.constraint_name == constraint


def test_migrations_match_table_definitions(db: Connection) -> None:
    # Covers tables, columns, keys and unique constraints; Alembic does not compare CHECKs.
    assert compare_metadata(MigrationContext.configure(db), metadata) == []
