import pytest
from fastapi.testclient import TestClient

from bonsai.api.app import create_app
from bonsai.config import Settings


@pytest.fixture
def client(offline_settings: Settings) -> TestClient:
    return TestClient(create_app(offline_settings))


def test_health_reports_unavailable_database_with_503(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}


def test_health_reports_ok_when_database_answers(test_database_url: str) -> None:
    client = TestClient(create_app(Settings(database_url=test_database_url)))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_is_not_served_without_api_prefix(client: TestClient) -> None:
    assert client.get("/health").status_code == 404


def test_health_rejects_unsupported_method(client: TestClient) -> None:
    assert client.post("/api/health").status_code == 405


def test_openapi_and_docs_live_under_api_prefix(client: TestClient) -> None:
    assert client.get("/api/openapi.json").status_code == 200
    assert client.get("/api/docs").status_code == 200
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/docs").status_code == 404
