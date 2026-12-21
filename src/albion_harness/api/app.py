from __future__ import annotations

import logging
import time

import httpx
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from albion_harness import __version__
from albion_harness.aodp import AodpClient
from albion_harness.api.chat_provider import build_chat_provider
from albion_harness.api.common import WEB_DIR, require_token_factory
from albion_harness.api.routes_builds import register as register_builds
from albion_harness.api.routes_catalog import register as register_catalog
from albion_harness.api.routes_chat import register as register_chat
from albion_harness.api.routes_health import register as register_health
from albion_harness.api.routes_market import register as register_market
from albion_harness.api.routes_overlay import register as register_overlay
from albion_harness.api.routes_tools import register as register_tools
from albion_harness.api.routes_watch import register as register_watch
from albion_harness.cache import Cache
from albion_harness.config import Settings
from albion_harness.items import Catalog

log = logging.getLogger("albion_harness")


def default_components(settings: Settings) -> tuple[Catalog, AodpClient]:
    cache = Cache(settings.db_path)
    client = httpx.Client(timeout=15.0, headers={"Accept-Encoding": "gzip"})
    catalog = Catalog(cache, client, settings.gameinfo_base, min_interval=1.0)
    aodp = AodpClient(
        settings.aodp_base,
        cache,
        ttl=settings.price_ttl,
        client=client,
        min_interval=settings.min_interval,
    )
    return catalog, aodp


def create_app(
    settings: Settings,
    catalog: Catalog | None = None,
    aodp: AodpClient | None = None,
    chat_provider: object | None = None,
) -> FastAPI:
    if catalog is None or aodp is None:
        default_catalog, default_aodp = default_components(settings)
        catalog = catalog or default_catalog
        aodp = aodp or default_aodp

    app = FastAPI(title="Albion Harness", version=__version__)
    app.state.settings = settings
    app.state.catalog = catalog
    app.state.aodp = aodp
    app.state.chat_provider = chat_provider or build_chat_provider(
        settings.chat_provider, settings, app.state
    )
    assets = WEB_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")
    dist = WEB_DIR / "dist"
    dist_assets = dist / "assets"
    if dist_assets.exists():
        app.mount("/app/assets", StaticFiles(directory=str(dist_assets)), name="app-assets")
    app.state.overlay_state = {
        "ok": True,
        "version": 1,
        "ts": 0,
        "status": "idle",
        "city": "",
        "item": "",
        "player": "",
        "ui": "",
        "open_ui": "",
        "lines": [],
        "anns": [],
        "meta": {},
    }
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_log(request: Request, call_next):
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            dur_ms = round((time.perf_counter() - start) * 1000, 2)
            path = request.url.path
            if path.startswith("/api") or path in {"/", "/app", "/tools", "/live"}:
                log.info(
                    "request method=%s path=%s status=%s duration_ms=%s",
                    request.method,
                    path,
                    status,
                    dur_ms,
                )

    require_token = require_token_factory(settings)

    register_health(app)
    register_catalog(app, require_token)
    register_market(app, require_token)
    register_tools(app, require_token)
    register_builds(app, require_token)
    register_watch(app, require_token)
    register_chat(app, require_token)
    register_overlay(app, require_token)

    return app
