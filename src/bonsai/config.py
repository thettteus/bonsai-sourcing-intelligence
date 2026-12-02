"""Settings read from environment variables (see .env.example)."""

import os
from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    database_url: str
    # Built UI to serve from the same origin; unset in local development (Vite serves it).
    ui_dist_dir: Path | None = None


def load_settings() -> Settings:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL is not set; see .env.example")
    return Settings(database_url=database_url, ui_dist_dir=os.environ.get("UI_DIST_DIR") or None)
