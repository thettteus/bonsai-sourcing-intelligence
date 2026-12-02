from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from bonsai.api.app import create_app
from bonsai.config import Settings

INDEX = "<!doctype html><title>Bonsai</title>"


@pytest.fixture
def client(tmp_path: Path, offline_settings: Settings) -> TestClient:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text(INDEX)
    (tmp_path / "assets" / "app.js").write_text("console.log('bonsai')")
    return TestClient(create_app(offline_settings.model_copy(update={"ui_dist_dir": tmp_path})))


@pytest.mark.parametrize("path", ["/", "/imports", "/catalog", "/catalog/anything?import=7"])
def test_ui_paths_serve_the_app(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 200
    assert response.text == INDEX


def test_assets_are_served(client: TestClient) -> None:
    response = client.get("/assets/app.js")

    assert response.status_code == 200
    assert response.text == "console.log('bonsai')"


def test_missing_asset_is_404_not_the_app(client: TestClient) -> None:
    assert client.get("/assets/missing.js").status_code == 404


@pytest.mark.parametrize("path", ["/api", "/api/", "/api/unknown"])
def test_unknown_api_paths_are_404_not_the_app(client: TestClient, path: str) -> None:
    response = client.get(path)

    assert response.status_code == 404
    assert response.text != INDEX


def test_api_routes_still_win_over_the_app(client: TestClient) -> None:
    assert client.get("/api/health").json()["database"] == "unavailable"


def test_ui_fallback_only_answers_get(client: TestClient) -> None:
    assert client.post("/catalog").status_code == 405


def test_missing_ui_build_fails_at_startup(tmp_path: Path, offline_settings: Settings) -> None:
    with pytest.raises(RuntimeError, match="UI build not found"):
        create_app(offline_settings.model_copy(update={"ui_dist_dir": tmp_path}))


def test_no_ui_routes_without_a_build(offline_settings: Settings) -> None:
    client = TestClient(create_app(offline_settings))

    assert client.get("/catalog").status_code == 404
