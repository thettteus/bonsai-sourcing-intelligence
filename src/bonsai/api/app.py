"""FastAPI application factory.

All HTTP endpoints live under ``API_PREFIX`` so the UI can own root paths such as
``/imports`` and ``/catalog`` when both are served from the same origin.
"""

from typing import Literal

from fastapi import APIRouter, FastAPI
from pydantic import BaseModel

API_PREFIX = "/api"


class HealthResponse(BaseModel):
    """Liveness only. Database and active snapshot readiness are added with persistence."""

    status: Literal["ok"]


def create_app() -> FastAPI:
    app = FastAPI(
        title="Bonsai",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
        openapi_url=f"{API_PREFIX}/openapi.json",
    )

    router = APIRouter(prefix=API_PREFIX)

    @router.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    app.include_router(router)
    return app
