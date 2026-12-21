from __future__ import annotations

from typing import Any

from fastapi import Depends, HTTPException

from albion_harness.api.common import ITEM_RE
from albion_harness.api.store import load_json_list, save_json_list, validate_watchlist_entry


def register(app, require_token):
    settings = app.state.settings
    aodp = app.state.aodp

    def _watch_read() -> list[dict[str, Any]]:
        return load_json_list(settings.data_dir, "watchlist")

    def _watch_write(items: list[dict[str, Any]]) -> None:
        save_json_list(settings.data_dir, "watchlist", items)

    def _ignore_read() -> list[dict[str, Any]]:
        return load_json_list(settings.data_dir, "ignorelist")

    def _ignore_write(items: list[dict[str, Any]]) -> None:
        save_json_list(settings.data_dir, "ignorelist", items)

    @app.get("/api/watchlist", dependencies=[Depends(require_token)])
    def watchlist_list() -> dict[str, Any]:
        return {"ok": True, "items": _watch_read()}

    @app.post("/api/watchlist", dependencies=[Depends(require_token)])
    def watchlist_add(payload: dict[str, Any]) -> dict[str, Any]:
        entry = validate_watchlist_entry(payload, item_re=ITEM_RE)
        items = _watch_read()
        items = [
            x
            for x in items
            if not (
                x.get("item") == entry["item"]
                and x.get("city") == entry["city"]
                and x.get("kind") == entry["kind"]
                and int(x.get("quality") or 1) == entry["quality"]
            )
        ]
        items.append(entry)
        items = items[:100]
        _watch_write(items)
        return {"ok": True, "items": items}

    @app.delete("/api/watchlist", dependencies=[Depends(require_token)])
    def watchlist_delete(
        item: str = "", city: str = "", kind: str = "", quality: int | None = None
    ) -> dict[str, Any]:
        items = [
            x
            for x in _watch_read()
            if not (
                (not item or x.get("item") == item)
                and (not city or x.get("city") == city)
                and (not kind or x.get("kind") == kind)
                and (quality is None or int(x.get("quality") or 1) == quality)
            )
        ]
        _watch_write(items)
        return {"ok": True, "items": items}

    @app.get("/api/alerts", dependencies=[Depends(require_token)])
    def alerts() -> dict[str, Any]:
        out = []
        for w in _watch_read():
            item = str(w.get("item") or "")
            if not ITEM_RE.match(item):
                continue
            quality = int(w.get("quality") or 1)
            try:
                data = aodp.fetch_prices(item, quality=quality)
            except Exception:
                continue
            city = str(w.get("city") or "")
            kind = str(w.get("kind") or "sell_below")
            threshold = int(w.get("threshold") or 0)
            rows = data.get("cities", [])
            if city:
                rows = [r for r in rows if r.get("city") == city]
            hit = None
            for r in rows:
                sell = int(r.get("sell_price_min") or 0)
                buy = int(r.get("buy_price_max") or 0)
                if kind == "sell_below" and sell > 0 and threshold > 0 and sell <= threshold:
                    hit = {"city": r.get("city"), "price": sell, "side": "sell"}
                    break
                if kind == "buy_above" and buy > 0 and threshold > 0 and buy >= threshold:
                    hit = {"city": r.get("city"), "price": buy, "side": "buy"}
                    break
            if hit:
                out.append({"watch": {**w, "quality": quality}, "hit": hit, "item": item})
        return {"ok": True, "alerts": out, "count": len(out)}

    @app.get("/api/ignorelist", dependencies=[Depends(require_token)])
    def ignore_list() -> dict[str, Any]:
        return {"ok": True, "items": _ignore_read()}

    @app.post("/api/ignorelist", dependencies=[Depends(require_token)])
    def ignore_add(payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise HTTPException(status_code=422, detail="payload inválido")
        name = str(payload.get("name") or "").strip()
        if len(name) < 2:
            raise HTTPException(status_code=422, detail="name inválido")
        if len(name) > 64:
            raise HTTPException(status_code=422, detail="name muito longo")
        reason = str(payload.get("reason") or "").strip()[:120]
        note = str(payload.get("note") or "").strip()[:240]
        items = _ignore_read()
        entry = {"name": name, "name_lc": name.lower(), "reason": reason, "note": note}
        items = [x for x in items if str(x.get("name_lc") or "").lower() != name.lower()]
        items.append(entry)
        items = items[:500]
        _ignore_write(items)
        return {"ok": True, "items": items}

    @app.delete("/api/ignorelist", dependencies=[Depends(require_token)])
    def ignore_delete(name: str = "") -> dict[str, Any]:
        name_lc = name.strip().lower()
        items = [
            x
            for x in _ignore_read()
            if not (name_lc and str(x.get("name_lc") or "").lower() == name_lc)
        ]
        _ignore_write(items)
        return {"ok": True, "items": items}
