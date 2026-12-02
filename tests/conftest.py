import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine

from bonsai.config import Settings

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"

# Port 1 refuses connections immediately: a database that is down, without waiting on timeouts.
UNREACHABLE_DATABASE_URL = "postgresql+psycopg://bonsai:unused@127.0.0.1:1/bonsai"


@pytest.fixture
def offline_settings() -> Settings:
    return Settings(database_url=UNREACHABLE_DATABASE_URL)


@pytest.fixture(scope="session")
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set; `make test` starts the test database")
    return url


@pytest.fixture(scope="session")
def migrated_engine(test_database_url: str) -> Iterator[Engine]:
    """Test database rebuilt from an empty schema once per run."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", test_database_url)
        config = Config(str(ALEMBIC_INI))
        command.downgrade(config, "base")
        command.upgrade(config, "head")
    engine = create_engine(test_database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(migrated_engine: Engine) -> Iterator[Connection]:
    """A connection whose changes are rolled back after each test."""
    with migrated_engine.connect() as connection:
        transaction = connection.begin()
        yield connection
        transaction.rollback()
