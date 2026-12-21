from __future__ import annotations

import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException

from albion_harness.api.common import ITEM_RE, json_read, json_write


def register(app, require_token):
    settings = app.state.settings

    def _json_read(name: str) -> list[dict[str, Any]]:
        return json_read(settings.data_dir, name)

    def _json_write(name: str, items: list[dict[str, Any]]) -> None:
        json_write(settings.data_dir, name, items)

    @app.get("/api/builds", dependencies=[Depends(require_token)])
    def builds_list() -> dict[str, Any]:
        return {"ok": True, "items": _json_read("builds")}

    @app.post("/api/builds", dependencies=[Depends(require_token)])
    def builds_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _json_read("builds")
        entry = {
            "id": str(payload.get("id") or secrets.token_hex(6)),
            "name": str(payload.get("name") or "").strip()[:80],
            "role": str(payload.get("role") or "").strip()[:40],
            "weapon": str(payload.get("weapon") or "").strip()[:60],
            "armor": str(payload.get("armor") or "").strip()[:60],
            "notes": str(payload.get("notes") or "").strip()[:500],
        }
        if not entry["name"]:
            raise HTTPException(status_code=422, detail="name obrigatório")
        items = [x for x in items if x.get("id") != entry["id"]]
        items.append(entry)
        _json_write("builds", items[:500])
        return {"ok": True, "items": items}

    @app.delete("/api/builds", dependencies=[Depends(require_token)])
    def builds_delete(id: str = "") -> dict[str, Any]:
        items = [x for x in _json_read("builds") if not (id and x.get("id") == id)]
        _json_write("builds", items)
        return {"ok": True, "items": items}

    @app.get("/api/specs", dependencies=[Depends(require_token)])
    def specs_list() -> dict[str, Any]:
        return {"ok": True, "items": _json_read("specs")}

    @app.post("/api/specs", dependencies=[Depends(require_token)])
    def specs_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _json_read("specs")
        entry = {
            "id": str(payload.get("id") or secrets.token_hex(6)),
            "name": str(payload.get("name") or "").strip()[:80],
            "mastery": int(payload.get("mastery") or 0),
            "spec": int(payload.get("spec") or 0),
        }
        if not entry["name"]:
            raise HTTPException(status_code=422, detail="name obrigatório")
        items = [x for x in items if x.get("id") != entry["id"]]
        items.append(entry)
        _json_write("specs", items[:1000])
        return {"ok": True, "items": items}

    @app.delete("/api/specs", dependencies=[Depends(require_token)])
    def specs_delete(id: str = "") -> dict[str, Any]:
        items = [x for x in _json_read("specs") if not (id and x.get("id") == id)]
        _json_write("specs", items)
        return {"ok": True, "items": items}

    @app.get("/api/portfolio", dependencies=[Depends(require_token)])
    def portfolio_list() -> dict[str, Any]:
        return {"ok": True, "items": _json_read("portfolio")}

    @app.post("/api/portfolio", dependencies=[Depends(require_token)])
    def portfolio_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _json_read("portfolio")
        item = str(payload.get("item") or "").strip().upper()
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        entry = {
            "id": str(payload.get("id") or secrets.token_hex(6)),
            "item": item,
            "city": str(payload.get("city") or "").strip(),
            "qty": int(payload.get("qty") or 0),
            "buy_price": int(payload.get("buy_price") or 0),
        }
        items = [x for x in items if x.get("id") != entry["id"]]
        items.append(entry)
        _json_write("portfolio", items[:1000])
        return {"ok": True, "items": items}

    @app.delete("/api/portfolio", dependencies=[Depends(require_token)])
    def portfolio_delete(id: str = "") -> dict[str, Any]:
        items = [x for x in _json_read("portfolio") if not (id and x.get("id") == id)]
        _json_write("portfolio", items)
        return {"ok": True, "items": items}

    @app.get("/api/lootlog", dependencies=[Depends(require_token)])
    def lootlog_list() -> dict[str, Any]:
        return {"ok": True, "items": _json_read("lootlog")}

    @app.post("/api/lootlog", dependencies=[Depends(require_token)])
    def lootlog_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _json_read("lootlog")
        entry = {
            "id": str(payload.get("id") or secrets.token_hex(6)),
            "item": str(payload.get("item") or "").strip()[:80],
            "qty": int(payload.get("qty") or 0),
            "silver": int(payload.get("silver") or 0),
            "note": str(payload.get("note") or "").strip()[:200],
            "ts": time.time(),
        }
        items.append(entry)
        _json_write("lootlog", items[-2000:])
        return {"ok": True, "items": items[-200:]}

