from __future__ import annotations

import time
from pathlib import Path

from fastapi.responses import HTMLResponse

from albion_harness import __version__
from albion_harness.api.common import index_html
from albion_harness.api.store import quarantine_count


def _db_accessible(db_path: Path) -> bool:
    try:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with open(db_path, "ab"):
            pass
        return True
    except Exception:
        return False


def register(app):
    @app.get("/api/health")
    def health() -> dict[str, object]:
        settings = app.state.settings
        return {
            "status": "ok",
            "version": __version__,
            "time": time.time(),
            "db": {
                "path": str(settings.db_path),
                "accessible": _db_accessible(settings.db_path),
            },
            "upstream": {
                "aodp_base": settings.aodp_base,
                "gameinfo_base": settings.gameinfo_base,
            },
            "config": {
                "chat_enabled": bool(settings.chat_enabled),
                "chat_autostart": bool(settings.chat_autostart),
                "cors_origins": list(settings.cors_origins),
                "token_configured": bool(settings.token),
            },
            "store": {
                "quarantined_files": quarantine_count(),
            },
        }

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.get("/app", response_class=HTMLResponse)
    @app.get("/app/{rest:path}", response_class=HTMLResponse)
    def app_index(rest: str = "") -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.get("/tools", response_class=HTMLResponse)
    def tools_page() -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.get("/live", response_class=HTMLResponse)
    def live() -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.get("/overlay", response_class=HTMLResponse)
    def overlay() -> HTMLResponse:
        from albion_harness.api.common import WEB_DIR

        p = WEB_DIR / "overlay.html"
        if p.exists():
            return HTMLResponse(
                p.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"}
            )
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})
