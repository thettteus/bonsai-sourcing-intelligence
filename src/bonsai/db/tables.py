"""Catalog schema (ADRs 0006-0009). The Alembic migrations create these tables;
tests/test_schema.py checks that the two do not drift apart."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData(
    naming_convention={
        "pk": "pk_%(table_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
    }
)

SLUG = "^[a-z0-9]+(-[a-z0-9]+)*$"
SKU = "^[A-Z0-9]+(-[A-Z0-9]+)*$"
SHA256_HEX = "^[0-9a-f]{64}$"
IMPORT_STATES = ("previewed", "validated", "committed", "failed", "cancelled")


def _created_at() -> Column:
    return Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now())


suppliers = Table(
    "suppliers",
    metadata,
    Column("id", Text, primary_key=True),
    Column("name", Text, nullable=False, unique=True),
    Column("currency", Text, nullable=False, server_default=text("'USD'")),
    Column("freight_cents", Integer, nullable=False),
    Column("lead_time_days", Integer, nullable=False),
    CheckConstraint(f"id ~ '{SLUG}'", name="id_slug"),
    CheckConstraint("currency = 'USD'", name="currency_usd"),
    CheckConstraint("freight_cents >= 0", name="freight_nonnegative"),
    CheckConstraint("lead_time_days >= 0", name="lead_time_nonnegative"),
)

container_sizes = Table(
    "container_sizes",
    metadata,
    Column("id", Text, primary_key=True),
    Column("label", Text, nullable=False, unique=True),
    CheckConstraint(f"id ~ '{SLUG}'", name="id_slug"),
)

container_size_aliases = Table(
    "container_size_aliases",
    metadata,
    Column("alias", Text, primary_key=True),
    Column("container_size_id", Text, ForeignKey("container_sizes.id"), nullable=False),
    CheckConstraint("alias <> ''", name="alias_not_empty"),
)

plants = Table(
    "plants",
    metadata,
    Column("id", Text, primary_key=True),
    Column("botanical_name", Text, nullable=False),
    Column("cultivar", Text),
    Column("common_name", Text),
    # A missing cultivar is a value: two plants with the same name and no cultivar collide.
    UniqueConstraint("botanical_name", "cultivar", postgresql_nulls_not_distinct=True),
    CheckConstraint(f"id ~ '{SLUG}'", name="id_slug"),
    CheckConstraint("botanical_name <> ''", name="botanical_name_not_empty"),
    CheckConstraint("cultivar <> ''", name="cultivar_not_empty"),
)

plant_aliases = Table(
    "plant_aliases",
    metadata,
    Column("alias", Text, primary_key=True),
    Column("plant_id", Text, ForeignKey("plants.id"), nullable=False),
    CheckConstraint("alias <> ''", name="alias_not_empty"),
)

products = Table(
    "products",
    metadata,
    Column("sku", Text, primary_key=True),
    Column("plant_id", Text, ForeignKey("plants.id"), nullable=False),
    Column("container_size_id", Text, ForeignKey("container_sizes.id"), nullable=False),
    UniqueConstraint("plant_id", "container_size_id"),
    CheckConstraint(f"sku ~ '{SKU}'", name="sku_format"),
)

dataset_snapshots = Table(
    "dataset_snapshots",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("content_hash", Text, nullable=False, unique=True),
    Column("schema_version", Integer, nullable=False),
    Column("artifact_path", Text, nullable=False),
    Column("offer_count", Integer, nullable=False),
    _created_at(),
    CheckConstraint(f"content_hash ~ '{SHA256_HEX}'", name="content_hash_sha256"),
    CheckConstraint("schema_version >= 1", name="schema_version_positive"),
    CheckConstraint("offer_count >= 0", name="offer_count_nonnegative"),
)

imports = Table(
    "imports",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("entity_type", Text, nullable=False),
    Column("supplier_id", Text, ForeignKey("suppliers.id")),
    Column("source_filename", Text, nullable=False),
    Column("content_sha256", Text, nullable=False),
    Column("state", Text, nullable=False),
    Column("revision", Integer, nullable=False, server_default=text("1")),
    Column("mapping", JSONB),
    Column("context", JSONB),
    Column("summary", JSONB),
    Column("snapshot_id", Integer, ForeignKey("dataset_snapshots.id")),
    _created_at(),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("committed_at", DateTime(timezone=True)),
    CheckConstraint("entity_type = 'offers'", name="entity_type_offers"),
    CheckConstraint(f"content_sha256 ~ '{SHA256_HEX}'", name="content_sha256"),
    CheckConstraint(f"state IN {IMPORT_STATES}", name="state_known"),
    CheckConstraint("revision >= 1", name="revision_positive"),
    CheckConstraint(
        "state <> 'committed' OR "
        "(supplier_id IS NOT NULL AND snapshot_id IS NOT NULL AND committed_at IS NOT NULL)",
        name="committed_is_complete",
    ),
)

offers = Table(
    "offers",
    metadata,
    Column("supplier_id", Text, ForeignKey("suppliers.id"), primary_key=True),
    Column("sku", Text, ForeignKey("products.sku"), primary_key=True),
    Column("unit_price_cents", Integer, nullable=False),
    Column("stock_units", Integer, nullable=False),
    Column("observed_on", Date, nullable=False),
    Column("import_id", Integer, ForeignKey("imports.id"), nullable=False),
    Column("source_row", Integer, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("unit_price_cents > 0", name="price_positive"),
    CheckConstraint("stock_units >= 0", name="stock_nonnegative"),
    CheckConstraint("source_row >= 1", name="source_row_positive"),
)

# Single row: the active snapshot pointer, and the row publishes lock to serialize.
catalog_state = Table(
    "catalog_state",
    metadata,
    Column("id", Boolean, primary_key=True, server_default=text("true")),
    Column("active_snapshot_id", Integer, ForeignKey("dataset_snapshots.id")),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    CheckConstraint("id", name="single_row"),
)
