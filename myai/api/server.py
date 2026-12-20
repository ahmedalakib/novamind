"""FastAPI application factory for NovaMind with strict localhost-only guard."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from myai.api.routes import router
from myai.config import ALLOWED_LOCAL_HOSTS, APP_NAME, APP_TAGLINE, APP_VERSION, DB_PATH
from myai.core.database import Database
from myai.core.ollama_client import OllamaClient

_ALLOWED_CLIENT_HOSTS = ALLOWED_LOCAL_HOSTS | {"testclient"}


def create_app(
    db_path: Path | str = DB_PATH,
    ollama_client_factory: Callable[[str], OllamaClient] | None = None,
) -> FastAPI:
    """Create and configure the NovaMind local FastAPI application."""
    app = FastAPI(
        title=f"{APP_NAME} Local API",
        description=APP_TAGLINE,
        version=APP_VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/openapi.json",
    )
    app.state.db = Database(db_path=db_path)
    app.state.ollama_client_factory = ollama_client_factory

    @app.middleware("http")
    async def restrict_to_localhost(request: Request, call_next):
        client_host = (request.client.host if request.client else "").lower()
        if client_host not in _ALLOWED_CLIENT_HOSTS:
            return JSONResponse(
                status_code=403,
                content={"detail": "Access restricted to localhost only."},
            )
        return await call_next(request)

    app.include_router(router)
    return app


app = create_app()
