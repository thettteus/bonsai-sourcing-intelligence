import os

import pytest

from bonsai.config import Settings

# Port 1 refuses connections immediately: a database that is down, without waiting on timeouts.
UNREACHABLE_DATABASE_URL = "postgresql+psycopg://bonsai:unused@127.0.0.1:1/bonsai"


@pytest.fixture
def offline_settings() -> Settings:
    return Settings(database_url=UNREACHABLE_DATABASE_URL)


@pytest.fixture
def test_database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set; `make test` starts the test database")
    return url
