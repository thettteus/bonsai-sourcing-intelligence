"""Architecture guard: ``domain`` and ``solver`` stay free of HTTP, persistence and UI.

Static check of import statements only; dynamic imports (``importlib``) are not detected.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"

FORBIDDEN_THIRD_PARTY = {
    "fastapi",
    "starlette",
    "uvicorn",
    "httpx",
    "httpx2",
    "sqlalchemy",
    "psycopg",
    "alembic",
}

# Internal bonsai packages each guarded package may import.
ALLOWED_INTERNAL = {
    "bonsai.domain": {"bonsai.domain"},
    "bonsai.solver": {"bonsai.domain", "bonsai.solver"},
}


def imported_modules(source: str, module: str, is_package: bool) -> set[str]:
    """Absolute dotted names imported by ``source``, resolving relative imports.

    ``from x import y`` yields ``x.y`` because ``y`` may be a submodule
    (``from bonsai import api``) as well as an attribute.
    """
    package = module.split(".") if is_package else module.split(".")[:-1]
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = [] if node.level == 0 else package[: len(package) - (node.level - 1)]
            target = ".".join([*base, *([node.module] if node.module else [])])
            names.update(f"{target}.{alias.name}" for alias in node.names)
    return names


def violations(source: str, module: str, is_package: bool, guarded: str) -> list[str]:
    allowed = ALLOWED_INTERNAL[guarded]
    found = []
    for name in sorted(imported_modules(source, module, is_package)):
        root = name.split(".")[0]
        if root in FORBIDDEN_THIRD_PARTY:
            found.append(name)
        elif root == "bonsai" and not any(
            name == pkg or name.startswith(f"{pkg}.") for pkg in allowed
        ):
            found.append(name)
    return found


def module_name(path: Path) -> tuple[str, bool]:
    parts = path.relative_to(SRC).with_suffix("").parts
    if parts[-1] == "__init__":
        return ".".join(parts[:-1]), True
    return ".".join(parts), False


@pytest.mark.parametrize("guarded", sorted(ALLOWED_INTERNAL))
def test_guarded_package_has_no_forbidden_imports(guarded: str) -> None:
    package_dir = SRC.joinpath(*guarded.split("."))
    files = sorted(package_dir.rglob("*.py"))
    assert files, f"{guarded} not found at {package_dir}"

    problems = {}
    for path in files:
        module, is_package = module_name(path)
        found = violations(path.read_text(encoding="utf-8"), module, is_package, guarded)
        if found:
            problems[str(path.relative_to(SRC))] = found

    assert problems == {}


# The checker itself must catch violations, otherwise the test above passes vacuously.


@pytest.mark.parametrize(
    "source",
    [
        "import fastapi",
        "from sqlalchemy.orm import Session",
        "import psycopg as pg",
        "from bonsai.db import tables",
        "from bonsai import api",
        "from bonsai.solver import model",
        "from .. import catalog",
        "from ..pipeline.gold import build",
    ],
)
def test_checker_flags_forbidden_imports_in_domain(source: str) -> None:
    assert violations(source, "bonsai.domain.offer", False, "bonsai.domain")


@pytest.mark.parametrize(
    "source",
    [
        "import decimal",
        "from dataclasses import dataclass",
        "from bonsai import domain",
        "from bonsai.domain.offer import Offer",
        "from . import money",
        "from .money import Cents",
    ],
)
def test_checker_allows_stdlib_and_own_package_in_domain(source: str) -> None:
    assert violations(source, "bonsai.domain.offer", False, "bonsai.domain") == []


def test_checker_allows_domain_but_not_catalog_in_solver() -> None:
    def check(source: str) -> list[str]:
        return violations(source, "bonsai.solver.model", False, "bonsai.solver")

    assert check("from ..domain import Offer") == []
    assert check("from ..catalog import load") == ["bonsai.catalog.load"]


def test_checker_resolves_relative_imports_from_package_init() -> None:
    def check(source: str) -> list[str]:
        return violations(source, "bonsai.solver", True, "bonsai.solver")

    assert check("from .. import api") == ["bonsai.api"]
    assert check("from . import model") == []
