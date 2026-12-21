from __future__ import annotations

from typing import Any

from fastapi import Depends, Query


def register(app, require_token):
    catalog = app.state.catalog

    @app.get("/api/items", dependencies=[Depends(require_token)])
    def items(
        q: str = Query(""),
        limit: int = Query(25, ge=1, le=100),
    ) -> dict[str, Any]:
        if len(q.strip()) < 2:
            return {"items": []}
        return {"items": catalog.search(q.strip(), limit=limit)}

    @app.get("/api/catalog", dependencies=[Depends(require_token)])
    def catalog_browse(
        category: str | None = Query(None),
        tier: int | None = Query(None, ge=1, le=8),
        enchant: int | None = Query(None, ge=0, le=4),
        q: str | None = Query(None),
        limit: int = Query(600, ge=1, le=1000),
    ) -> dict[str, Any]:
        return catalog.browse(
            category=(category or "").strip() or None,
            tier=tier,
            enchant=enchant,
            q=q,
            limit=limit,
        )
