from pathlib import Path

import pytest

from bonsai.config import load_settings


def test_missing_database_url_fails_with_a_clear_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        load_settings()


def test_empty_database_url_is_treated_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")

    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        load_settings()


def test_reads_database_url_and_optional_ui_dir(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db/bonsai")
    monkeypatch.setenv("UI_DIST_DIR", "/app/ui-dist")

    settings = load_settings()

    assert settings.database_url == "postgresql+psycopg://u:p@db/bonsai"
    assert settings.ui_dist_dir == Path("/app/ui-dist")


@pytest.mark.parametrize("value", [None, ""])
def test_ui_dir_is_optional(monkeypatch: pytest.MonkeyPatch, value: str | None) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db/bonsai")
    if value is None:
        monkeypatch.delenv("UI_DIST_DIR", raising=False)
    else:
        monkeypatch.setenv("UI_DIST_DIR", value)

    assert load_settings().ui_dist_dir is None
