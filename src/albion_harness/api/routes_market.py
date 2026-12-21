from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
from fastapi import Depends, HTTPException, Query
from fastapi.responses import HTMLResponse

from albion_harness.aodp import UpstreamError
from albion_harness.api.common import ITEM_RE, normalize_market_item
from albion_harness.flip import routes as flip_routes


def register(app, require_token):
    settings = app.state.settings
    aodp = app.state.aodp
    catalog = app.state.catalog

    @app.get("/api/item/{item_id}", dependencies=[Depends(require_token)])
    def item_data(item_id: str) -> dict[str, Any]:
        if not ITEM_RE.match(item_id):
            raise HTTPException(status_code=422, detail="item inválido")
        key = f"itemdata:{item_id.upper()}"
        cached = aodp.cache.get(key)
        if cached is not None and cached[1]:
            return {**cached[0], "stale": False}
        base = item_id.split("@", 1)[0].upper()
        url = f"{settings.gameinfo_base.rstrip('/')}/api/gameinfo/items/{base}/data"
        try:
            r = httpx.get(url, timeout=12.0, headers={"Accept": "application/json"})
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, dict):
                raise UpstreamError("resposta item inesperada")
            payload = {
                "ok": True,
                "item": item_id.upper(),
                "data": data,
                "fetched_at": time.time(),
            }
            aodp.cache.set(key, payload, 3600)
            return {**payload, "stale": False}
        except Exception as exc:  # noqa: BLE001
            if cached is not None:
                return {**cached[0], "stale": True}
            raise HTTPException(
                status_code=502, detail=f"Gameinfo item indisponível: {exc}"
            ) from exc

    @app.get("/api/market/top", dependencies=[Depends(require_token)])
    def market_top(
        item: str = Query(...),
        quality: int = Query(1, ge=1, le=5),
        limit: int = Query(8, ge=1, le=20),
    ) -> dict[str, Any]:
        norm = normalize_market_item(item, quality)
        try:
            data = aodp.fetch_prices(norm["item_id"], quality=norm["quality"])
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc
        rows = data.get("cities", [])
        sells = sorted(
            [r for r in rows if int(r.get("sell_price_min") or 0) > 0],
            key=lambda r: r["sell_price_min"],
        )
        buys = sorted(
            [r for r in rows if int(r.get("buy_price_max") or 0) > 0],
            key=lambda r: r["buy_price_max"],
            reverse=True,
        )
        return {
            "ok": True,
            "item": norm["item_id"],
            "quality": norm["quality"],
            "enchant": norm["enchant"],
            "tier": norm["tier"],
            "stale": data.get("stale", False),
            "best_sells": sells[:limit],
            "best_buys": buys[:limit],
        }

    @app.get("/api/export/prices", dependencies=[Depends(require_token)])
    def export_prices(item: str = Query(...), quality: int = Query(1, ge=1, le=5)) -> HTMLResponse:
        norm = normalize_market_item(item, quality)
        try:
            data = aodp.fetch_prices(norm["item_id"], quality=norm["quality"])
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc
        lines = [
            "city,quality,sell_price_min,buy_price_max,sell_price_min_date,buy_price_max_date,has_data"
        ]
        for r in data.get("cities", []):
            lines.append(
                ",".join(
                    [
                        str(r.get("city", "")),
                        str(r.get("quality", "")),
                        str(r.get("sell_price_min", 0)),
                        str(r.get("buy_price_max", 0)),
                        str(r.get("sell_price_min_date", "")),
                        str(r.get("buy_price_max_date", "")),
                        str(r.get("has_data", False)).lower(),
                    ]
                )
            )
        body = "\n".join(lines) + "\n"
        filename = f"{norm['item_id']}-q{norm['quality']}-prices.csv"
        return HTMLResponse(
            body,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )

    @app.get("/api/prices", dependencies=[Depends(require_token)])
    def prices(
        item: str = Query(...),
        cities: str | None = Query(None),
        quality: int = Query(1, ge=1, le=5),
    ) -> dict[str, Any]:
        norm = normalize_market_item(item, quality)
        city_list = [c.strip() for c in cities.split(",") if c.strip()] if cities else None
        try:
            data = aodp.fetch_prices(norm["item_id"], cities=city_list, quality=norm["quality"])
            return {
                **data,
                "item": norm["item_id"],
                "quality": norm["quality"],
                "enchant": norm["enchant"],
                "tier": norm["tier"],
            }
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc

    @app.get("/api/history", dependencies=[Depends(require_token)])
    def history(
        item: str = Query(...),
        cities: str | None = Query(None),
        time_scale: int = Query(6, ge=1, le=24),
        quality: int = Query(1, ge=1, le=5),
    ) -> dict[str, Any]:
        norm = normalize_market_item(item, quality)
        city_list = [c.strip() for c in cities.split(",") if c.strip()] if cities else None
        try:
            data = aodp.fetch_history(
                norm["item_id"], cities=city_list, time_scale=time_scale, quality=norm["quality"]
            )
            return {
                **data,
                "item": norm["item_id"],
                "quality": norm["quality"],
                "enchant": norm["enchant"],
                "tier": norm["tier"],
            }
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc

    @app.get("/api/flip", dependencies=[Depends(require_token)])
    def flip(
        item: str = Query(...),
        quality: int = Query(1, ge=1, le=5),
        tax: float = Query(0.08, ge=0.0, le=1.0),
        extra_cost: float = Query(0.0, ge=0.0),
    ) -> dict[str, Any]:
        norm = normalize_market_item(item, quality)
        try:
            data = aodp.fetch_prices(norm["item_id"], quality=norm["quality"])
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc
        found = flip_routes(data["cities"], tax=tax, extra_cost=extra_cost)
        return {
            "item": norm["item_id"],
            "quality": norm["quality"],
            "enchant": norm["enchant"],
            "tier": norm["tier"],
            "stale": data["stale"],
            "routes": found,
            "reason": None if found else "sem rota lucrativa com os dados atuais",
        }

    @app.get("/api/opportunities", dependencies=[Depends(require_token)])
    def opportunities(
        items: str | None = Query(None),
        tax: float = Query(0.08, ge=0.0, le=1.0),
        limit: int = Query(8, ge=1, le=20),
        quality: int = Query(1, ge=1, le=5),
    ) -> dict[str, Any]:

        default_items = [
            "T4_BAG",
            "T5_BAG",
            "T4_WOOD",
            "T5_WOOD",
            "T6_WOOD",
            "T4_ORE",
            "T5_ORE",
            "T4_HIDE",
            "T4_FIBER",
            "T4_ROCK",
            "T4_POTION_HEAL",
            "T4_MEAL_STEW",
            "T4_MOUNT_HORSE",
        ]
        raw_names = [s.strip() for s in (items.split(",") if items else default_items) if s.strip()]
        norms: list[dict[str, Any]] = []
        for n in raw_names:
            if not ITEM_RE.match(n):
                continue
            try:
                norms.append(normalize_market_item(n, quality))
            except Exception:
                continue
        names = norms[:20]
        out: list[dict[str, Any]] = []
        stale_any = False

        def _one(norm: dict[str, Any]) -> tuple[bool, dict[str, Any] | None]:
            name = norm["item_id"]
            q = int(norm.get("quality") or quality)
            try:
                data = aodp.fetch_prices(name, quality=q)
            except UpstreamError:
                return False, None
            stale = bool(data.get("stale"))
            rs = flip_routes(data["cities"], tax=tax)
            it = catalog.get(name)
            label = it["name_pt"] if it else name
            tier = it["tier"] if it else None
            sells = [c for c in data["cities"] if c.get("sell_price_min", 0) > 0]
            buys = [c for c in data["cities"] if c.get("buy_price_max", 0) > 0]
            best_ask = min(sells, key=lambda c: c["sell_price_min"]) if sells else None
            best_bid = max(buys, key=lambda c: c["buy_price_max"]) if buys else None
            spread = None
            spread_pct = None
            if best_ask and best_bid:
                spread = best_ask["sell_price_min"] - best_bid["buy_price_max"]
                denom = best_ask["sell_price_min"]
                spread_pct = (spread / denom) * 100 if denom else None
            top = rs[0] if rs else None
            insight = None
            if top:
                insight = (
                    f"Compre em {top['buy_city']} ({int(top['buy_price'])}s) "
                    f"e venda em {top['sell_city']} por {int(top['profit'])}s/un "
                    f"líquido ({top['roi_pct']:.1f}% ROI)."
                )
            elif best_ask and best_bid and spread is not None:
                insight = (
                    f"Spread {int(spread)}s ({spread_pct:.1f}%). "
                    f"Ask: {best_ask['city']} {best_ask['sell_price_min']}s; "
                    f"bid: {best_bid['city']} {best_bid['buy_price_max']}s."
                )
            elif best_ask:
                insight = (
                    f"Menor venda em {best_ask['city']} por {best_ask['sell_price_min']}s. "
                    "Sem ordem de compra forte."
                )
            return stale, {
                "item": name,
                "name": label,
                "tier": tier,
                "quality": q,
                "enchant": norm.get("enchant", 0),
                "best_route": top,
                "best_ask": (
                    {"city": best_ask["city"], "price": best_ask["sell_price_min"]}
                    if best_ask
                    else None
                ),
                "best_bid": (
                    {"city": best_bid["city"], "price": best_bid["buy_price_max"]}
                    if best_bid
                    else None
                ),
                "spread": spread,
                "spread_pct": round(spread_pct, 2) if spread_pct is not None else None,
                "insight": insight,
            }

        max_workers = min(4, max(1, len(names)))
        with ThreadPoolExecutor(max_workers=max_workers) as ex:
            for stale, row in ex.map(_one, names):
                stale_any = stale_any or stale
                if row:
                    out.append(row)
        out.sort(
            key=lambda x: (
                1 if x["best_route"] else 0,
                x["best_route"]["profit"] if x["best_route"] else 0,
                -(x["spread_pct"] or 9999),
            ),
            reverse=True,
        )
        return {
            "quality": quality,
            "stale": stale_any,
            "count": len(out[:limit]),
            "items": out[:limit],
        }
