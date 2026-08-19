"""Fabrica da aplicacao FastAPI."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from claude_cockpit.logging_config import configure_logging
from claude_cockpit.settings import Settings, get_settings
from claude_cockpit.web.errors import register_error_handlers
from claude_cockpit.web.routers import accounts, maintenance, usage

STATIC_DIRNAME = "static"
API_PREFIX = "/api"


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or get_settings()
    configure_logging(resolved.log_level)

    app = FastAPI(
        title="Claude Cockpit API",
        version="1.0.0",
        summary="Uso, custo estimado e janela de contexto das contas Claude Code",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    # Prefixo /api: mesmo caminho no dev (proxy do Vite) e no container, onde o
    # backend serve o frontend na mesma origem.
    app.include_router(accounts.router, prefix=API_PREFIX)
    app.include_router(usage.router, prefix=API_PREFIX)
    app.include_router(maintenance.router, prefix=API_PREFIX)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    _mount_frontend(app)
    return app


def _mount_frontend(app: FastAPI) -> None:
    """Serve o build do frontend quando ele existe (modo container)."""
    static_dir = Path(__file__).resolve().parent.parent / STATIC_DIRNAME
    index = static_dir / "index.html"
    if not index.is_file():
        return

    assets = static_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str) -> FileResponse:
        candidate = static_dir / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index)


app = create_app()
