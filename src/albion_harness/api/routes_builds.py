from __future__ import annotations

import secrets
import time
from typing import Any

from fastapi import Depends, HTTPException

from albion_harness.api.common import ITEM_RE
from albion_harness.api.store import (
    load_json_list,
    save_json_list,
    validate_build_entry,
    validate_portfolio_entry,
    validate_spec_entry,
)


def register(app, require_token):
    settings = app.state.settings

    def _load(name: str) -> list[dict[str, Any]]:
        return load_json_list(settings.data_dir, name)

    def _save(name: str, items: list[dict[str, Any]]) -> None:
        save_json_list(settings.data_dir, name, items)

    @app.get("/api/builds", dependencies=[Depends(require_token)])
    def builds_list() -> dict[str, Any]:
        return {"ok": True, "items": _load("builds")}

    @app.post("/api/builds", dependencies=[Depends(require_token)])
    def builds_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _load("builds")
        entry = validate_build_entry(payload)
        entry["id"] = str(entry.get("id") or secrets.token_hex(6))
        if not entry["name"]:
            raise HTTPException(status_code=422, detail="name obrigatório")
        items = [x for x in items if x.get("id") != entry["id"]]
        items.append(entry)
        _save("builds", items[:500])
        return {"ok": True, "items": items[:500]}

    @app.delete("/api/builds", dependencies=[Depends(require_token)])
    def builds_delete(id: str = "") -> dict[str, Any]:
        items = [x for x in _load("builds") if not (id and x.get("id") == id)]
        _save("builds", items)
        return {"ok": True, "items": items}

    @app.get("/api/specs", dependencies=[Depends(require_token)])
    def specs_list() -> dict[str, Any]:
        return {"ok": True, "items": _load("specs")}

    @app.post("/api/specs", dependencies=[Depends(require_token)])
    def specs_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _load("specs")
        entry = validate_spec_entry(payload)
        entry["id"] = str(entry.get("id") or secrets.token_hex(6))
        items = [x for x in items if x.get("id") != entry["id"]]
        items.append(entry)
        _save("specs", items[:1000])
        return {"ok": True, "items": items[:1000]}

    @app.delete("/api/specs", dependencies=[Depends(require_token)])
    def specs_delete(id: str = "") -> dict[str, Any]:
        items = [x for x in _load("specs") if not (id and x.get("id") == id)]
        _save("specs", items)
        return {"ok": True, "items": items}

    @app.get("/api/portfolio", dependencies=[Depends(require_token)])
    def portfolio_list() -> dict[str, Any]:
        return {"ok": True, "items": _load("portfolio")}

    @app.post("/api/portfolio", dependencies=[Depends(require_token)])
    def portfolio_add(payload: dict[str, Any]) -> dict[str, Any]:
        items = _load("portfolio")
        entry = validate_portfolio_entry(payload, item_re=ITEM_RE)
        entry["id"] = str(entry.get("id") or secrets.token_hex(6))
        items = [x for x in items if x.get("id") != entry["id"]]
        items.append(entry)
        _save("portfolio", items[:1000])
        return {"ok": True, "items": items[:1000]}

    @app.delete("/api/portfolio", dependencies=[Depends(require_token)])
    def portfolio_delete(id: str = "") -> dict[str, Any]:
        items = [x for x in _load("portfolio") if not (id and x.get("id") == id)]
        _save("portfolio", items)
        return {"ok": True, "items": items}

    @app.get("/api/lootlog", dependencies=[Depends(require_token)])
    def lootlog_list() -> dict[str, Any]:
        return {"ok": True, "items": _load("lootlog")}

    @app.post("/api/lootlog", dependencies=[Depends(require_token)])
    def lootlog_add(payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise HTTPException(status_code=422, detail="payload inválido")
        items = _load("lootlog")
        entry = {
            "id": str(payload.get("id") or secrets.token_hex(6)),
            "item": str(payload.get("item") or "").strip()[:80],
            "qty": int(payload.get("qty") or 0),
            "silver": int(payload.get("silver") or 0),
            "note": str(payload.get("note") or "").strip()[:200],
            "ts": time.time(),
        }
        items.append(entry)
        _save("lootlog", items[-2000:])
        return {"ok": True, "items": items[-200:]}
