"""Catalog schema (ADRs 0006-0009).

Revision ID: 0001
Revises:
Create Date: 2026-12-01 20:00:26.000501
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "container_sizes",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_container_sizes_id_slug")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_container_sizes")),
        sa.UniqueConstraint("label", name=op.f("uq_container_sizes_label")),
    )
    op.create_table(
        "dataset_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("content_hash", sa.Text(), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("artifact_path", sa.Text(), nullable=False),
        sa.Column("offer_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "content_hash ~ '^[0-9a-f]{64}$'", name=op.f("ck_dataset_snapshots_content_hash_sha256")
        ),
        sa.CheckConstraint(
            "offer_count >= 0", name=op.f("ck_dataset_snapshots_offer_count_nonnegative")
        ),
        sa.CheckConstraint(
            "schema_version >= 1", name=op.f("ck_dataset_snapshots_schema_version_positive")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_dataset_snapshots")),
        sa.UniqueConstraint("content_hash", name=op.f("uq_dataset_snapshots_content_hash")),
    )
    op.create_table(
        "plants",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("botanical_name", sa.Text(), nullable=False),
        sa.Column("cultivar", sa.Text(), nullable=True),
        sa.Column("common_name", sa.Text(), nullable=True),
        sa.CheckConstraint("botanical_name <> ''", name=op.f("ck_plants_botanical_name_not_empty")),
        sa.CheckConstraint("cultivar <> ''", name=op.f("ck_plants_cultivar_not_empty")),
        sa.CheckConstraint("id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_plants_id_slug")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_plants")),
        sa.UniqueConstraint(
            "botanical_name",
            "cultivar",
            name=op.f("uq_plants_botanical_name_cultivar"),
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("currency", sa.Text(), server_default=sa.text("'USD'"), nullable=False),
        sa.Column("freight_cents", sa.Integer(), nullable=False),
        sa.Column("lead_time_days", sa.Integer(), nullable=False),
        sa.CheckConstraint("currency = 'USD'", name=op.f("ck_suppliers_currency_usd")),
        sa.CheckConstraint("id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_suppliers_id_slug")),
        sa.CheckConstraint("freight_cents >= 0", name=op.f("ck_suppliers_freight_nonnegative")),
        sa.CheckConstraint("lead_time_days >= 0", name=op.f("ck_suppliers_lead_time_nonnegative")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_suppliers")),
        sa.UniqueConstraint("name", name=op.f("uq_suppliers_name")),
    )
    op.create_table(
        "catalog_state",
        sa.Column("id", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("active_snapshot_id", sa.Integer(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("id", name=op.f("ck_catalog_state_single_row")),
        sa.ForeignKeyConstraint(
            ["active_snapshot_id"],
            ["dataset_snapshots.id"],
            name=op.f("fk_catalog_state_active_snapshot_id"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_catalog_state")),
    )
    op.create_table(
        "container_size_aliases",
        sa.Column("alias", sa.Text(), nullable=False),
        sa.Column("container_size_id", sa.Text(), nullable=False),
        sa.CheckConstraint("alias <> ''", name=op.f("ck_container_size_aliases_alias_not_empty")),
        sa.ForeignKeyConstraint(
            ["container_size_id"],
            ["container_sizes.id"],
            name=op.f("fk_container_size_aliases_container_size_id"),
        ),
        sa.PrimaryKeyConstraint("alias", name=op.f("pk_container_size_aliases")),
    )
    op.create_table(
        "imports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("entity_type", sa.Text(), nullable=False),
        sa.Column("supplier_id", sa.Text(), nullable=True),
        sa.Column("source_filename", sa.Text(), nullable=False),
        sa.Column("content_sha256", sa.Text(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("mapping", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("context", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("summary", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("snapshot_id", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("committed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "content_sha256 ~ '^[0-9a-f]{64}$'", name=op.f("ck_imports_content_sha256")
        ),
        sa.CheckConstraint("entity_type = 'offers'", name=op.f("ck_imports_entity_type_offers")),
        sa.CheckConstraint(
            "state <> 'committed' OR (supplier_id IS NOT NULL AND snapshot_id IS NOT NULL AND committed_at IS NOT NULL)",
            name=op.f("ck_imports_committed_is_complete"),
        ),
        sa.CheckConstraint(
            "state IN ('previewed', 'validated', 'committed', 'failed', 'cancelled')",
            name=op.f("ck_imports_state_known"),
        ),
        sa.CheckConstraint("revision >= 1", name=op.f("ck_imports_revision_positive")),
        sa.ForeignKeyConstraint(
            ["snapshot_id"], ["dataset_snapshots.id"], name=op.f("fk_imports_snapshot_id")
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id"], ["suppliers.id"], name=op.f("fk_imports_supplier_id")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_imports")),
    )
    op.create_table(
        "plant_aliases",
        sa.Column("alias", sa.Text(), nullable=False),
        sa.Column("plant_id", sa.Text(), nullable=False),
        sa.CheckConstraint("alias <> ''", name=op.f("ck_plant_aliases_alias_not_empty")),
        sa.ForeignKeyConstraint(
            ["plant_id"], ["plants.id"], name=op.f("fk_plant_aliases_plant_id")
        ),
        sa.PrimaryKeyConstraint("alias", name=op.f("pk_plant_aliases")),
    )
    op.create_table(
        "products",
        sa.Column("sku", sa.Text(), nullable=False),
        sa.Column("plant_id", sa.Text(), nullable=False),
        sa.Column("container_size_id", sa.Text(), nullable=False),
        sa.CheckConstraint("sku ~ '^[A-Z0-9]+(-[A-Z0-9]+)*$'", name=op.f("ck_products_sku_format")),
        sa.ForeignKeyConstraint(
            ["container_size_id"],
            ["container_sizes.id"],
            name=op.f("fk_products_container_size_id"),
        ),
        sa.ForeignKeyConstraint(["plant_id"], ["plants.id"], name=op.f("fk_products_plant_id")),
        sa.PrimaryKeyConstraint("sku", name=op.f("pk_products")),
        sa.UniqueConstraint(
            "plant_id", "container_size_id", name=op.f("uq_products_plant_id_container_size_id")
        ),
    )
    op.create_table(
        "offers",
        sa.Column("supplier_id", sa.Text(), nullable=False),
        sa.Column("sku", sa.Text(), nullable=False),
        sa.Column("unit_price_cents", sa.Integer(), nullable=False),
        sa.Column("stock_units", sa.Integer(), nullable=False),
        sa.Column("observed_on", sa.Date(), nullable=False),
        sa.Column("import_id", sa.Integer(), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("source_row >= 1", name=op.f("ck_offers_source_row_positive")),
        sa.CheckConstraint("stock_units >= 0", name=op.f("ck_offers_stock_nonnegative")),
        sa.CheckConstraint("unit_price_cents > 0", name=op.f("ck_offers_price_positive")),
        sa.ForeignKeyConstraint(["import_id"], ["imports.id"], name=op.f("fk_offers_import_id")),
        sa.ForeignKeyConstraint(["sku"], ["products.sku"], name=op.f("fk_offers_sku")),
        sa.ForeignKeyConstraint(
            ["supplier_id"], ["suppliers.id"], name=op.f("fk_offers_supplier_id")
        ),
        sa.PrimaryKeyConstraint("supplier_id", "sku", name=op.f("pk_offers")),
    )
    # The single catalog_state row: no active snapshot until the first publish.
    op.execute("INSERT INTO catalog_state (id) VALUES (true)")


def downgrade() -> None:
    op.drop_table("offers")
    op.drop_table("products")
    op.drop_table("plant_aliases")
    op.drop_table("imports")
    op.drop_table("container_size_aliases")
    op.drop_table("catalog_state")
    op.drop_table("suppliers")
    op.drop_table("plants")
    op.drop_table("dataset_snapshots")
    op.drop_table("container_sizes")
