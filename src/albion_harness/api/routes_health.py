from __future__ import annotations

from fastapi.responses import HTMLResponse

from albion_harness import __version__
from albion_harness.api.common import index_html


def register(app):
    @app.get("/api/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "version": __version__}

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
