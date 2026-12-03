"""Fictional master data for a reproducible demo: suppliers, container sizes, plants, SKUs.

Offers are not seeded: they arrive through an offers import. Run with ``make seed``.
Aliases are written already normalized (ADR 0006: lowercase, accents folded,
punctuation removed, single spaces), so matching can compare normalized input to them.
"""

from sqlalchemy import Connection, Table, create_engine
from sqlalchemy.dialects.postgresql import insert

from bonsai.config import load_settings
from bonsai.db.tables import (
    container_size_aliases,
    container_sizes,
    plant_aliases,
    plants,
    products,
    suppliers,
)

SUPPLIERS = [
    {"id": "mossgate", "name": "Mossgate Growers", "freight_cents": 18000, "lead_time_days": 5},
    {"id": "quillfern", "name": "Quillfern Nursery", "freight_cents": 9500, "lead_time_days": 3},
    {
        "id": "tallowmere",
        "name": "Tallowmere Plant Farm",
        "freight_cents": 4500,
        "lead_time_days": 10,
    },
    {
        "id": "brindlewood",
        "name": "Brindlewood Wholesale",
        "freight_cents": 25000,
        "lead_time_days": 2,
    },
]

GALLONS = [1, 3, 5, 7, 15]
CONTAINER_SIZES = [{"id": f"{n}gal", "label": f"{n} gal"} for n in GALLONS]
CONTAINER_SIZE_ALIASES = [
    {"alias": alias, "container_size_id": f"{n}gal"}
    for n in GALLONS
    for alias in (f"{n}", f"{n}g", f"{n}gal", f"{n} gal", f"{n} gallon", f"{n} gallons")
]

# (id, botanical name, cultivar, common name, aliases, SKU prefix, sizes in gallons)
_PLANTS = [
    (
        "acer-palmatum-bloodgood",
        "Acer palmatum",
        "Bloodgood",
        "Japanese maple",
        ["acer palmatum bloodgood", "japanese maple bloodgood", "bloodgood japanese maple"],
        "ACPA-BLOODGOOD",
        [3, 7],
    ),
    (
        "acer-palmatum",
        "Acer palmatum",
        None,
        "Japanese maple",
        ["acer palmatum", "japanese maple"],
        "ACPA",
        [3],
    ),
    (
        "juniperus-procumbens-nana",
        "Juniperus procumbens",
        "Nana",
        "Japanese garden juniper",
        ["juniperus procumbens nana", "japanese garden juniper nana", "dwarf garden juniper"],
        "JUPR-NANA",
        [1, 3],
    ),
    (
        "pinus-thunbergii",
        "Pinus thunbergii",
        None,
        "Japanese black pine",
        ["pinus thunbergii", "pinus thunbergiana", "japanese black pine"],
        "PITH",
        [5],
    ),
    (
        "ulmus-parvifolia",
        "Ulmus parvifolia",
        None,
        "Chinese elm",
        ["ulmus parvifolia", "chinese elm", "lacebark elm"],
        "ULPA",
        [3, 5],
    ),
    (
        "buxus-microphylla-winter-gem",
        "Buxus microphylla",
        "Winter Gem",
        "Littleleaf boxwood",
        ["buxus microphylla winter gem", "winter gem boxwood", "boxwood winter gem"],
        "BUMI-WINTER-GEM",
        [1, 3],
    ),
    (
        "ficus-microcarpa",
        "Ficus microcarpa",
        None,
        "Chinese banyan",
        ["ficus microcarpa", "chinese banyan", "ginseng ficus"],
        "FIMI",
        [1],
    ),
    (
        "carpinus-betulus",
        "Carpinus betulus",
        None,
        "European hornbeam",
        ["carpinus betulus", "european hornbeam", "common hornbeam"],
        "CABE",
        [15],
    ),
    (
        "lagerstroemia-indica-dynamite",
        "Lagerstroemia indica",
        "Dynamite",
        "Crape myrtle",
        [
            "lagerstroemia indica dynamite",
            "dynamite crape myrtle",
            "dynamite crepe myrtle",
            "crape myrtle dynamite",
        ],
        "LAIN-DYNAMITE",
        [7, 15],
    ),
    (
        "zelkova-serrata",
        "Zelkova serrata",
        None,
        "Japanese zelkova",
        ["zelkova serrata", "japanese zelkova"],
        "ZESE",
        [5],
    ),
]

PLANTS = [
    {"id": pid, "botanical_name": name, "cultivar": cultivar, "common_name": common}
    for pid, name, cultivar, common, *_ in _PLANTS
]
PLANT_ALIASES = [
    {"alias": alias, "plant_id": pid} for pid, *_, aliases, _, _ in _PLANTS for alias in aliases
]
PRODUCTS = [
    {"sku": f"{prefix}-{n}G", "plant_id": pid, "container_size_id": f"{n}gal"}
    for pid, *_, prefix, sizes in _PLANTS
    for n in sizes
]

# Parents before children, for the foreign keys.
SEED: list[tuple[Table, list[dict]]] = [
    (suppliers, SUPPLIERS),
    (container_sizes, CONTAINER_SIZES),
    (container_size_aliases, CONTAINER_SIZE_ALIASES),
    (plants, PLANTS),
    (plant_aliases, PLANT_ALIASES),
    (products, PRODUCTS),
]


def seed(connection: Connection) -> dict[str, int]:
    """Insert missing seed rows; existing rows are left as they are. Returns rows inserted."""
    inserted = {}
    for table, rows in SEED:
        # RETURNING lists only inserted rows; rowcount is -1 for a multi-row insert.
        statement = insert(table).values(rows).on_conflict_do_nothing()
        returned = connection.execute(statement.returning(*table.primary_key.columns)).all()
        inserted[table.name] = len(returned)
    return inserted


def main() -> None:
    engine = create_engine(load_settings().database_url)
    with engine.begin() as connection:
        inserted = seed(connection)
    engine.dispose()
    for table, count in inserted.items():
        print(f"{table}: {count} inserted")


if __name__ == "__main__":
    main()
