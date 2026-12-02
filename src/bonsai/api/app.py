"""FastAPI application factory.

All HTTP endpoints live under ``API_PREFIX`` so the UI owns every other path (ADR 0001).
"""

import logging
from typing import Literal

from fastapi import APIRouter, FastAPI, HTTPException, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from bonsai.config import Settings, load_settings

API_PREFIX = "/api"

logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    """Readiness. Active snapshot availability is added once snapshots exist."""

    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable"]


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    engine = create_engine(
        settings.database_url, pool_pre_ping=True, connect_args={"connect_timeout": 3}
    )

    app = FastAPI(
        title="Bonsai",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
        openapi_url=f"{API_PREFIX}/openapi.json",
    )

    router = APIRouter(prefix=API_PREFIX)

    @router.get(
        "/health", response_model=HealthResponse, responses={503: {"model": HealthResponse}}
    )
    def health(response: Response) -> HealthResponse:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except SQLAlchemyError as exc:
            logger.warning("health: database unavailable (%s)", type(exc).__name__)
            response.status_code = 503
            return HealthResponse(status="unavailable", database="unavailable")
        return HealthResponse(status="ok", database="ok")

    app.include_router(router)

    if settings.ui_dist_dir is not None:
        index = settings.ui_dist_dir / "index.html"
        if not index.is_file():
            raise RuntimeError(f"UI build not found at {index}")
        app.mount("/assets", StaticFiles(directory=settings.ui_dist_dir / "assets"), name="assets")

        # Every non-API GET serves the SPA so deep links survive a reload. No file lookup
        # from the path: assets come only from the StaticFiles mount above.
        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str) -> FileResponse:
            if path == "api" or path.startswith("api/"):
                raise HTTPException(status_code=404)
            return FileResponse(index)

    return app
