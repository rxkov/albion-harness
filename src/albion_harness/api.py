from __future__ import annotations

import json
import re
import secrets
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from albion_harness import __version__
from albion_harness.aodp import AodpClient, UpstreamError
from albion_harness.cache import Cache
from albion_harness.config import Settings
from albion_harness.flip import routes as flip_routes
from albion_harness.intel import danger_score
from albion_harness.items import Catalog
from albion_harness.overlay import build_annotations, detect_city

ITEM_RE = re.compile(r"^[A-Za-z0-9_@]{1,64}$")
WEB_DIR = Path(__file__).parent / "web"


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
) -> FastAPI:
    if catalog is None or aodp is None:
        default_catalog, default_aodp = default_components(settings)
        catalog = catalog or default_catalog
        aodp = aodp or default_aodp

    app = FastAPI(title="Albion Harness", version=__version__)
    app.state.settings = settings
    app.state.catalog = catalog
    app.state.aodp = aodp
    assets = WEB_DIR / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")
    dist = WEB_DIR / "dist"
    dist_assets = dist / "assets"
    if dist_assets.exists():
        app.mount("/app/assets", StaticFiles(directory=str(dist_assets)), name="app-assets")
    app.state.overlay_state = {
        "ok": True,
        "ts": 0,
        "status": "idle",
        "city": "",
        "item": "",
        "lines": [],
        "anns": [],
        "meta": {},
    }
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    def require_token(request: Request) -> None:
        if not settings.token:
            return
        token = request.headers.get("X-Harness-Token") or request.cookies.get("harness_token")
        if not token or not secrets.compare_digest(token, settings.token):
            raise HTTPException(status_code=401, detail="token inválido")

    def index_html() -> str:
        dist_index = WEB_DIR / "dist" / "index.html"
        if dist_index.exists():
            return dist_index.read_text(encoding="utf-8")
        return (WEB_DIR / "index.html").read_text(encoding="utf-8")

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "version": __version__}

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.get("/app", response_class=HTMLResponse)
    @app.get("/app/{rest:path}", response_class=HTMLResponse)
    def app_index(rest: str = "") -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    def _price_item_avg(item_id: str, city: str) -> int:
        try:
            rows = aodp.fetch_prices(item_id, cities=[city] if city else None, qualities=[1])
        except Exception:
            return 0
        best = 0
        for r in rows:
            v = int(r.get("sell_price_min") or 0)
            if v > 0 and (best == 0 or v < best):
                best = v
        if best == 0:
            try:
                rows = aodp.fetch_prices(item_id, qualities=[1])
                for r in rows:
                    v = int(r.get("sell_price_min") or 0)
                    if v > 0 and (best == 0 or v < best):
                        best = v
            except Exception:
                pass
        return best

    def _equip_value(equipment: dict[str, Any], city: str) -> dict[str, Any]:
        total = 0
        parts = []
        for slot, it in (equipment or {}).items():
            if not isinstance(it, dict):
                continue
            t = str(it.get("Type") or "").strip()
            if not t:
                continue
            p = _price_item_avg(t, city)
            total += p
            parts.append({"slot": slot, "type": t, "price": p})
        return {"total": total, "parts": parts}

    def _gi_get(path: str) -> dict[str, Any] | list[Any] | None:
        url = f"{settings.gameinfo_base.rstrip('/')}/api/gameinfo{path}"
        try:
            r = httpx.get(url, timeout=10.0, headers={"Accept": "application/json"})
            if r.status_code != 200:
                return None
            return r.json()
        except Exception:
            return None

    def _player_scan_impl(name: str, city: str = "") -> dict[str, Any]:
        name = name.strip()
        if not name:
            raise HTTPException(status_code=422, detail="name vazio")
        from urllib.parse import quote

        data = _gi_get(f"/search?q={quote(name)}") or {}
        players = (data.get("players") or []) if isinstance(data, dict) else []
        target = None
        for p in players:
            if str(p.get("Name", "")).lower() == name.lower():
                target = p
                break
        if not target and players:
            target = players[0]
        if not target:
            return {"ok": True, "found": False, "name": name}
        pid = str(target.get("Id") or "")
        detail = _gi_get(f"/players/{pid}") if pid else {}
        if not isinstance(detail, dict):
            detail = {}
        equip: dict[str, Any] = {}
        inv: list[Any] = []
        last = None
        if pid:
            kills = _gi_get(f"/players/{pid}/deaths")
            if isinstance(kills, list) and kills:
                k0 = kills[0] if isinstance(kills[0], dict) else {}
                victim = k0.get("Victim") or {}
                equip = victim.get("Equipment") or {}
                inv = victim.get("Inventory") or []
                killer = k0.get("Killer") or {}
                last = {
                    "eventId": k0.get("EventId"),
                    "time": k0.get("TimeStamp"),
                    "killer": killer.get("Name"),
                }
        val = _equip_value(equip, city)
        inv_total = 0
        for it in inv:
            if isinstance(it, dict):
                t = str(it.get("Type") or "")
                if t:
                    inv_total += _price_item_avg(t, city)
        return {
            "ok": True,
            "found": True,
            "name": detail.get("Name") or target.get("Name"),
            "id": pid,
            "guild": detail.get("GuildName") or target.get("GuildName") or "",
            "alliance": detail.get("AllianceName") or target.get("AllianceName") or "",
            "killFame": detail.get("KillFame") or target.get("KillFame") or 0,
            "deathFame": detail.get("DeathFame") or target.get("DeathFame") or 0,
            "fameRatio": detail.get("FameRatio") or target.get("FameRatio") or 0,
            "avgIp": detail.get("AverageItemPower") or 0,
            "equipValue": val.get("total", 0),
            "invValue": inv_total,
            "totalValue": int(val.get("total", 0)) + int(inv_total),
            "equipment": val.get("parts", []),
            "lastDeath": last,
        }

    @app.get("/api/player", dependencies=[Depends(require_token)])
    def player_scan(name: str = Query(..., min_length=2), city: str = "") -> dict[str, Any]:
        return _player_scan_impl(name, city)

    @app.get("/api/gold", dependencies=[Depends(require_token)])
    def gold() -> dict[str, Any]:
        key = "gold:all"
        cached = aodp.cache.get(key)
        if cached is not None and cached[1]:
            return {**cached[0], "stale": False}
        try:
            url = f"{settings.aodp_base.rstrip('/')}/api/v2/stats/gold.json"
            r = httpx.get(
                url,
                params={"count": 24},
                timeout=10.0,
                headers={"Accept-Encoding": "gzip", "User-Agent": "albion-harness/0.1"},
            )
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, list):
                raise UpstreamError("resposta gold inesperada")
            points = []
            for row in data[-96:]:
                price = int(row.get("price") or 0)
                ts = row.get("timestamp") or ""
                if price > 0:
                    points.append({"t": ts, "price": price})
            payload = {
                "ok": True,
                "points": points,
                "latest": (points[-1] if points else None),
                "fetched_at": time.time(),
            }
            aodp.cache.set(key, payload, max(settings.price_ttl, 300))
            return {**payload, "stale": False}
        except Exception as exc:  # noqa: BLE001
            if cached is not None:
                return {**cached[0], "stale": True}
            raise HTTPException(status_code=502, detail=f"AODP gold indisponível: {exc}") from exc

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
        limit: int = Query(8, ge=1, le=20),
    ) -> dict[str, Any]:
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        try:
            data = aodp.fetch_prices(item)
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
            "item": item,
            "stale": data.get("stale", False),
            "best_sells": sells[:limit],
            "best_buys": buys[:limit],
        }

    @app.get("/api/calc", dependencies=[Depends(require_token)])
    @app.post("/api/calc", dependencies=[Depends(require_token)])
    def calc(request: Request, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        body = payload or {}
        kind = str(body.get("kind") or request.query_params.get("kind") or "").strip().lower()
        from albion_harness.calculators import (
            craft_profit,
            destiny_board_points,
            emv_flip,
            item_power,
            premium_break_even,
            repair_cost,
            salvage_value,
            transmute_cost,
            transport_profit,
            upgrade_cost,
        )

        args = body.get("args") or {}
        qp = request.query_params
        if kind == "flip":
            buy = float(args.get("buy", qp.get("buy", 0)) or 0)
            sell = float(args.get("sell", qp.get("sell", 0)) or 0)
            tax = float(args.get("tax", qp.get("tax", 0)) or 0)
            setup = float(args.get("setup", qp.get("setup", 0)) or 0)
            # tax/setup come as percent in UI (6.5 => 6.5%)
            tax_pct = tax / 100.0 if tax > 1 else tax
            setup_pct = setup / 100.0 if setup > 1 else setup
            fees = sell * (tax_pct + setup_pct)
            profit = sell - buy - fees
            roi = (profit / buy * 100.0) if buy > 0 else None
            result = {
                "buy": buy,
                "sell": sell,
                "tax_pct": tax_pct,
                "setup_pct": setup_pct,
                "fees": round(fees, 2),
                "profit": round(profit, 2),
                "roi": round(roi, 4) if roi is not None else None,
            }
            return {"ok": True, "kind": kind, "result": result, **result}
        if kind == "craft":
            return {"ok": True, "kind": kind, "result": craft_profit(**args)}
        if kind == "transmute":
            return {"ok": True, "kind": kind, "result": transmute_cost(**args)}
        if kind == "upgrade":
            return {"ok": True, "kind": kind, "result": upgrade_cost(**args)}
        if kind == "salvage":
            return {"ok": True, "kind": kind, "result": salvage_value(**args)}
        if kind == "transport":
            return {"ok": True, "kind": kind, "result": transport_profit(**args)}
        if kind == "emv_flip":
            return {"ok": True, "kind": kind, "result": emv_flip(**args)}
        if kind == "repair":
            return {"ok": True, "kind": kind, "result": repair_cost(**args)}
        if kind == "item_power":
            ip = item_power(int(args.get("tier", 4)), int(args.get("enchant", 0)))
            return {"ok": True, "kind": kind, "result": {"item_power": ip}}
        if kind == "destiny":
            return {
                "ok": True,
                "kind": kind,
                "result": destiny_board_points(float(args.get("fame", 0))),
            }
        if kind == "premium":
            return {
                "ok": True,
                "kind": kind,
                "result": premium_break_even(
                    float(args.get("premium_cost_silver", 0)),
                    float(args.get("profit_per_day", 0)),
                ),
            }
        raise HTTPException(status_code=422, detail="kind de cálculo inválido")

    @app.get("/api/export/prices", dependencies=[Depends(require_token)])
    def export_prices(item: str = Query(...), quality: int = Query(1, ge=1, le=5)) -> HTMLResponse:
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        try:
            data = aodp.fetch_prices(item, quality=quality)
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
        return HTMLResponse(
            body,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={item}-prices.csv"},
        )

    def _json_store(name: str) -> Path:
        p = settings.data_dir / f"{name}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def _json_read(name: str) -> list[dict[str, Any]]:
        p = _json_store(name)
        if not p.exists():
            return []
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _json_write(name: str, items: list[dict[str, Any]]) -> None:
        body = json.dumps(items, ensure_ascii=False, indent=2)
        _json_store(name).write_text(body, encoding="utf-8")

    def _crud(name: str, key: str) -> None:
        pass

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

    @app.get("/api/features", dependencies=[Depends(require_token)])
    def features() -> dict[str, Any]:
        # Feature map inspired by AFM/OpenRadar/ZQRadar; implemented locally.
        return {
            "ok": True,
            "source_recon": {
                "afm": "https://albionfreemarket.com/pt-br (sitemap+routes)",
                "openradar": "https://github.com/Nouuu/Albion-Online-OpenRadar",
                "zqradar": "https://github.com/Zeldruck/Albion-Online-ZQRadar",
                "albion_radar": "https://albion-radar.com/",
            },
            "implemented": [
                "pricecheck",
                "history",
                "flip",
                "opportunities",
                "gold",
                "market_top",
                "item_data",
                "export_prices_csv",
                "calc(craft/transmute/upgrade/salvage/transport/emv_flip/repair/item_power/destiny/premium)",
                "player_scan",
                "player_danger",
                "player_kills",
                "watchlist_alerts",
                "ignorelist",
                "builds_local",
                "specs_local",
                "portfolio_local",
                "lootlog_local",
                "overlay_live",
                "assets_afm_local",
            ],
            "afm_routes_seen": [
                "/pricecheck",
                "/gold-price",
                "/flipper",
                "/emv-flipper",
                "/crafting",
                "/refining-calculator",
                "/transmutation-calculator",
                "/transport",
                "/traderoutes",
                "/farming",
                "/itempower",
                "/repaircost",
                "/destiny-calculator",
                "/journals",
                "/study-calculator",
                "/salvage-calculator",
                "/upgrade-calculator",
                "/builds",
                "/yourspecs",
                "/portfolio",
                "/loot-logger",
                "/topitems",
                "/metaitems",
            ],
        }

    @app.get("/tools", response_class=HTMLResponse)
    def tools_page() -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.post("/api/overlay/state")
    def overlay_state_set(payload: dict[str, Any]) -> dict[str, Any]:
        # no auth required from local overlay; keeps last snapshot for /live view
        payload = payload or {}
        payload["ts"] = time.time()
        payload["ok"] = True
        # cap size
        lines = payload.get("lines") or []
        if isinstance(lines, list) and len(lines) > 300:
            payload["lines"] = lines[:300]
        anns = payload.get("anns") or []
        if isinstance(anns, list) and len(anns) > 20:
            payload["anns"] = anns[:20]
        app.state.overlay_state = payload
        return {"ok": True}

    @app.get("/api/overlay/state")
    def overlay_state_get() -> dict[str, Any]:
        state = dict(getattr(app.state, "overlay_state", {}) or {})
        state.setdefault("ok", True)
        state["age"] = max(0.0, time.time() - float(state.get("ts") or 0))
        return state

    @app.post("/api/overlay/hud", dependencies=[Depends(require_token)])
    def overlay_hud(payload: dict[str, Any]) -> dict[str, Any]:
        city = str(payload.get("city") or "").strip()
        item = str(payload.get("item") or "").strip().upper()
        player = str(payload.get("player") or "").strip()
        out: dict[str, Any] = {
            "ok": True,
            "city": city,
            "item": item,
            "gold": 0,
            "prices": [],
            "best_sell": None,
            "best_buy": None,
            "flips": [],
            "player": None,
            "danger": None,
            "advice": "",
        }
        try:
            cached = aodp.cache.get("gold:all")
            if cached is not None:
                latest = (cached[0] or {}).get("latest") or {}
                out["gold"] = int(latest.get("price") or 0)
        except Exception:  # noqa: BLE001
            pass
        if item and ITEM_RE.match(item):
            try:
                data = aodp.fetch_prices(item)
                rows = [r for r in (data.get("cities") or []) if r.get("has_data")]
                shown = [r for r in rows if not city or r.get("city") == city]
                out["prices"] = (shown or rows)[:8]
                sells = [r for r in rows if int(r.get("sell_price_min") or 0) > 0]
                buys = [r for r in rows if int(r.get("buy_price_max") or 0) > 0]
                if sells:
                    out["best_sell"] = min(sells, key=lambda r: int(r["sell_price_min"]))
                if buys:
                    out["best_buy"] = max(buys, key=lambda r: int(r["buy_price_max"]))
                out["flips"] = flip_routes(data.get("cities", []))[:3]
                if out["flips"]:
                    f0 = out["flips"][0]
                    out["advice"] = (
                        f"flip: comprar em {f0.get('buy_city')} ({f0.get('buy_price')}) "
                        f"e vender em {f0.get('sell_city')} ({f0.get('sell_price')}) "
                        f"lucro {float(f0.get('profit') or 0):.0f}"
                    )
                elif out["best_sell"]:
                    bs0 = out["best_sell"]
                    out["advice"] = f"menor ask: {bs0.get('sell_price_min')} em {bs0.get('city')}"
                    if out["best_buy"]:
                        bb0 = out["best_buy"]
                        out["advice"] += (
                            f" · maior bid: {bb0.get('buy_price_max')} em {bb0.get('city')}"
                        )
            except Exception:  # noqa: BLE001
                pass
        if player:
            try:
                scan = _player_scan_impl(player, city)
                if scan.get("found"):
                    out["player"] = {
                        "name": scan.get("name"),
                        "guild": scan.get("guild"),
                        "killFame": scan.get("killFame"),
                        "avgIp": scan.get("avgIp"),
                        "totalValue": scan.get("totalValue"),
                    }
                    out["danger"] = danger_score(scan)
            except Exception:  # noqa: BLE001
                pass
        return out

    @app.get("/live", response_class=HTMLResponse)
    def live() -> HTMLResponse:
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

    @app.get("/overlay", response_class=HTMLResponse)
    def overlay() -> HTMLResponse:
        # legacy static overlay (in-game window) if present; otherwise SPA
        p = WEB_DIR / "overlay.html"
        if p.exists():
            return HTMLResponse(
                p.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"}
            )
        return HTMLResponse(index_html(), headers={"Cache-Control": "no-store"})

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

    @app.get("/api/prices", dependencies=[Depends(require_token)])
    def prices(
        item: str = Query(...),
        cities: str | None = Query(None),
        quality: int = Query(1, ge=1, le=5),
    ) -> dict[str, Any]:
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        city_list = [c.strip() for c in cities.split(",") if c.strip()] if cities else None
        try:
            return aodp.fetch_prices(item, cities=city_list, quality=quality)
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc

    @app.get("/api/history", dependencies=[Depends(require_token)])
    def history(
        item: str = Query(...),
        cities: str | None = Query(None),
        time_scale: int = Query(6, ge=1, le=24),
        quality: int = Query(1, ge=1, le=5),
    ) -> dict[str, Any]:
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        city_list = [c.strip() for c in cities.split(",") if c.strip()] if cities else None
        try:
            return aodp.fetch_history(
                item, cities=city_list, time_scale=time_scale, quality=quality
            )
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc

    @app.get("/api/flip", dependencies=[Depends(require_token)])
    def flip(
        item: str = Query(...),
        tax: float = Query(0.08, ge=0.0, le=1.0),
        extra_cost: float = Query(0.0, ge=0.0),
    ) -> dict[str, Any]:
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        try:
            data = aodp.fetch_prices(item)
        except UpstreamError as exc:
            raise HTTPException(status_code=502, detail=f"AODP indisponível: {exc}") from exc
        found = flip_routes(data["cities"], tax=tax, extra_cost=extra_cost)
        return {
            "item": item,
            "stale": data["stale"],
            "routes": found,
            "reason": None if found else "sem rota lucrativa com os dados atuais",
        }

    def _ensure_opencode() -> str:
        base = settings.opencode_base.rstrip("/")
        try:
            with httpx.Client(timeout=2.0) as client:
                r = client.get(f"{base}/global/health")
                if r.status_code == 200:
                    return base
        except Exception:
            pass
        # auto-start local opencode serve (user asked not to run anything manually)
        port = base.rsplit(":", 1)[-1]
        if not port.isdigit():
            port = "4097"
        log = open("/tmp/opencode-serve.log", "ab")
        subprocess.Popen(
            ["opencode", "serve", "--port", port, "--hostname", "127.0.0.1"],
            cwd=str(Path.cwd()),
            stdout=log,
            stderr=log,
            start_new_session=True,
        )
        deadline = time.time() + 15
        while time.time() < deadline:
            time.sleep(0.5)
            try:
                with httpx.Client(timeout=2.0) as client:
                    r = client.get(f"{base}/global/health")
                    if r.status_code == 200:
                        return base
            except Exception:
                pass
        return base

    def _opencode_chat(prompt: str, model: str, thread: str = "geral") -> str:
        base = _ensure_opencode()
        # model format: "providerID/modelID" (modelID may contain slashes)
        if "/" in model:
            provider_id, model_id = model.split("/", 1)
        else:
            provider_id, model_id = "opencode-free", model

        thread = re.sub(r"[^A-Za-z0-9_@:-]", "_", (thread or "geral"))[:64] or "geral"
        # OCR analyses are one-shot: reuse would grow context and answer from old frames
        ephemeral = thread == "ocr"
        sessions = getattr(app.state, "chat_sessions", None)
        if sessions is None:
            sessions = {}
            app.state.chat_sessions = sessions

        def _delete_session(c: httpx.Client, sid: str) -> None:
            try:
                c.delete(f"{base}/session/{sid}")
            except Exception:
                pass

        before_ids: set[str] = set()
        with httpx.Client(timeout=20.0) as client:
            session_id = None if ephemeral else sessions.get(thread)
            if session_id:
                chk = client.get(f"{base}/session/{session_id}")
                if chk.status_code != 200:
                    session_id = None
            if not session_id:
                r = client.post(
                    f"{base}/session",
                    json={"title": f"albion-harness:{thread}"},
                )
                r.raise_for_status()
                session_id = r.json()["id"]
                if not ephemeral:
                    sessions[thread] = session_id
            else:
                mr = client.get(f"{base}/session/{session_id}/message")
                if mr.status_code == 200 and isinstance(mr.json(), list):
                    before_ids = {
                        str(m.get("info", {}).get("id"))
                        for m in mr.json()
                        if isinstance(m, dict)
                    }

            body: dict[str, Any] = {
                "model": {"providerID": provider_id, "modelID": model_id},
                "parts": [{"type": "text", "text": prompt}],
            }
            agent = (settings.chat_agent or "").strip()
            if agent:
                body["agent"] = agent
            try:
                r = client.post(f"{base}/session/{session_id}/prompt_async", json=body)
                if r.status_code == 404:
                    # fallback endpoint name
                    r = client.post(f"{base}/session/{session_id}/message", json=body)
                    r.raise_for_status()
                    return _extract_assistant_text(r.json())
                r.raise_for_status()
            except Exception:
                if ephemeral:
                    _delete_session(client, session_id)
                raise

            deadline = time.time() + 90
            last_text = ""
            result = ""
            try:
                while time.time() < deadline:
                    time.sleep(1.0)
                    mr = client.get(f"{base}/session/{session_id}/message")
                    if mr.status_code != 200:
                        continue
                    msgs = mr.json()
                    if isinstance(msgs, dict) and "data" in msgs:
                        msgs = msgs["data"]
                    if not isinstance(msgs, list):
                        continue
                    for msg in reversed(msgs):
                        info = msg.get("info", {})
                        if info.get("role") != "assistant":
                            continue
                        if str(info.get("id") or "") in before_ids:
                            continue
                        text = _parts_text(msg.get("parts", []))
                        if text:
                            last_text = text
                        err = info.get("error")
                        if err:
                            raise RuntimeError(str(err.get("message") or err))
                        if text and info.get("time", {}).get("completed"):
                            result = text
                            break
                    if result:
                        break
                if not result:
                    if last_text:
                        result = last_text
                    else:
                        raise RuntimeError("timeout aguardando resposta do modelo")
            finally:
                if ephemeral:
                    _delete_session(client, session_id)
            return result

    def _parts_text(parts: list[dict[str, Any]]) -> str:
        out = []
        for p in parts or []:
            if p.get("type") == "text":
                t = str(p.get("text") or "").strip()
                if t:
                    out.append(t)
        return "\n".join(out).strip()

    def _extract_assistant_text(data: dict[str, Any]) -> str:
        # response from sync /message endpoint
        if isinstance(data, dict):
            parts = data.get("parts") or []
            text = _parts_text(parts)
            if text:
                return text
            info = data.get("info") or {}
            if info.get("error"):
                raise RuntimeError(str(info["error"]))
        return ""

    def _parse_ocr_lines(raw_lines: Any) -> list[dict[str, Any]]:
        lines: list[dict[str, Any]] = []
        if not isinstance(raw_lines, list):
            return lines
        for ln in raw_lines[:400]:
            if not isinstance(ln, dict):
                continue
            t = str(ln.get("text") or "").strip()
            if not t:
                continue
            try:
                x = int(ln.get("x") or 0)
                y = int(ln.get("y") or 0)
                w = int(ln.get("w") or 0)
                h = int(ln.get("h") or 0)
            except (TypeError, ValueError):
                x = y = w = h = 0
            lines.append({"text": t[:400], "x": x, "y": y, "w": w, "h": h})
        return lines

    def _chat_call(prompt: str, model: str, thread: str = "ocr") -> str:
        fn = getattr(app.state, "chat_fn", None)
        if fn is not None:
            return fn(prompt, model, thread)
        return _opencode_chat(prompt, model, thread)

    @app.post("/api/ocr-analyze", dependencies=[Depends(require_token)])
    def ocr_analyze(payload: dict[str, Any]) -> dict[str, Any]:
        lines = _parse_ocr_lines(payload.get("lines"))
        text = str(payload.get("text") or "").strip()
        if not text and lines:
            text = "\n".join(line["text"] for line in lines)
        if not text:
            raise HTTPException(status_code=422, detail="texto OCR vazio")
        if len(text) > 12000:
            text = text[:12000]
        image = payload.get("image") if isinstance(payload.get("image"), dict) else {}
        try:
            img_w = int(image.get("w") or 0) or 1024
            img_h = int(image.get("h") or 0) or 768
        except (TypeError, ValueError):
            img_w, img_h = 1024, 768
        img_w = max(64, min(img_w, 16384))
        img_h = max(64, min(img_h, 16384))
        city = str(payload.get("city") or "").strip() or detect_city(lines)
        system = (
            "Você analisa OCR da tela do Albion Online. "
            "Responda SOMENTE JSON válido, sem markdown. "
            'Formato: {"player":"nick se visível","map":"mapa/local se visível",'
            '"open_ui":"inventory|bank|market|map|chest|craft|none",'
            '"hovered_item":"item sob mouse/tooltip se visível",'
            '"item_query":"nome buscável pt-br (ex: madeira t4)",'
            '"item_id":"T?_... ou vazio","city":"cidade mercado se visível",'
            '"action":"buy|sell|flip|check","prices_seen":[],'
            '"chat":[{"nick":"","msg":""}],'
            '"translation":"tradução pt-br de chat/msg estrangeiro",'
            '"advice":"frase curta pt-br do que fazer"}. '
            "Chat espanhol/inglês -> translation. Campo desconhecido = vazio/[]."
        )
        prompt = (
            system
            + "\n\nCIDADE_DO_USUARIO: "
            + (city or "?")
            + "\n\nTEXTO_OCR:\n"
            + text
            + "\n\nJSON:"
        )
        model = settings.chat_model
        try:
            out = _chat_call(prompt, model, "ocr")
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail=f"falha ao analisar OCR: {exc}") from exc
        out = (out or "").strip()
        m = re.search(r"\{.*\}", out, re.S)
        obj: dict[str, Any] = {}
        if m:
            try:
                obj = json.loads(m.group(0))
            except Exception:
                obj = {}
        if not obj:
            obj = {
                "item_query": "",
                "item_id": "",
                "city": city,
                "action": "check",
                "prices_seen": [],
                "translation": "",
                "advice": out[:300],
            }
        meta = {
            "player": str(obj.get("player") or ""),
            "map": str(obj.get("map") or ""),
            "open_ui": str(obj.get("open_ui") or "none"),
            "city": str(obj.get("city") or city),
            "item_query": str(obj.get("item_query") or ""),
            "item_id": str(obj.get("item_id") or ""),
            "hovered_item": str(obj.get("hovered_item") or ""),
            "action": str(obj.get("action") or "check"),
            "advice": str(obj.get("advice") or ""),
            "chat": obj.get("chat") if isinstance(obj.get("chat"), list) else [],
        }
        translation = str(obj.get("translation") or "")
        anns = build_annotations(
            lines,
            img_w,
            img_h,
            translation=translation,
            advice=meta["advice"],
            city=meta["city"],
            item=meta["item_id"],
        )
        return {
            "ok": True,
            "model": model,
            "agent": settings.chat_agent,
            "result": obj,
            "meta": meta,
            "translation": translation,
            "anns": anns,
            "image": {"w": img_w, "h": img_h},
        }

    def _google_translate(text: str, target: str, source: str = "auto") -> tuple[str, str]:
        # Public Google translate endpoint (no API key). Returns (translated, detected_source).
        url = "https://translate.googleapis.com/translate_a/single"
        params = {"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text}
        r = httpx.get(url, params=params, timeout=10.0)
        r.raise_for_status()
        data = r.json()
        parts = []
        for seg in data[0] or []:
            if seg and seg[0]:
                parts.append(str(seg[0]))
        translated = "".join(parts).strip()
        detected = ""
        try:
            detected = str(data[2] or "")
        except Exception:
            detected = ""
        return translated, detected

    @app.post("/api/translate", dependencies=[Depends(require_token)])
    def translate(payload: dict[str, Any]) -> dict[str, Any]:
        text = str(payload.get("text") or "").strip()
        if not text:
            raise HTTPException(status_code=422, detail="texto vazio")
        if len(text) > 2000:
            raise HTTPException(status_code=422, detail="texto muito longo")
        nick = str(payload.get("nick") or "").strip()[:48]
        direction = str(payload.get("direction") or "auto").strip().lower()
        try:
            if direction == "to_pt":
                out, detected = _google_translate(text, "pt", "auto")
            elif direction == "to_es":
                out, detected = _google_translate(text, "es", "auto")
            else:
                # auto: detect then flip pt<->es; other langs -> pt
                _out_pt, detected = _google_translate(text, "pt", "auto")
                det = (detected or "").lower()
                if det.startswith("pt"):
                    out, _ = _google_translate(text, "es", "pt")
                elif det.startswith("es"):
                    out = _out_pt
                else:
                    out = _out_pt
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail=f"falha ao traduzir: {exc}") from exc
        out = (out or "").strip()
        if not out:
            raise HTTPException(status_code=502, detail="tradução vazia")
        return {
            "ok": True,
            "model": "google-translate",
            "agent": "translate",
            "nick": nick,
            "translation": out,
        }

    @app.post("/api/chat", dependencies=[Depends(require_token)])
    def chat(payload: dict[str, Any]) -> dict[str, Any]:
        message = str(payload.get("message") or "").strip()
        if not message:
            raise HTTPException(status_code=422, detail="mensagem vazia")
        if len(message) > 800:
            raise HTTPException(status_code=422, detail="mensagem muito longa")

        thread = str(payload.get("thread") or "geral").strip() or "geral"
        context = payload.get("context") or {}
        ctx = {
            "selected_item": context.get("selected_item"),
            "city": context.get("city"),
            "tax": context.get("tax"),
            "qty": context.get("qty"),
            "prices": context.get("prices"),
            "flip": context.get("flip"),
            "history_summary": context.get("history_summary"),
        }
        focus = str(ctx.get("focus") or "geral")
        extra = ""
        if focus == "venda":
            extra = "Foco: VENDA (onde vender, preço sugerido, líquido)."
        elif focus == "flip":
            extra = "Foco: FLIP/ARBITRAGEM (compra->venda, lucro/un, ROI, risco)."
        elif focus == "item":
            extra = "Foco: ITEM (resumo do mercado, spread, melhor ação)."
        knowledge = (
            "CONHECIMENTO DO PRODUTO (Albion Free Market / Harness): "
            "Mercado: ask=menor venda, bid=maior compra, spread=bid-ask por cidade (AODP). "
            "Flip: comprar barato e vender caro noutra cidade; considerar taxa/setup e volume. "
            "Black Market (Caerleon): compara preço de cidade vs BM. "
            "Crafting: custo=materiais+taxa+retorno; lucro=venda-custo-impostos. "
            "Refining: refino com bônus de cidade/retorno. "
            "Transmutação: trocar tier/recurso; conferir spread. "
            "Transporte: mover entre cidades; considerar peso, risco e lucro por viagem. "
            "Farming: seeds em ilha/farm plot; lucro depende de seed, tempo, foco e preço. "
            "Island/farm: foco rega seeds e nutre animais. "
            "Item Power/specs: tier, encantamento, qualidade, mastery/spec. "
            "Repair/premium/destiny board/watchlist: considerar no custo e planejamento. "
            "Seja concreto e use números do contexto."
        )
        system = (
            "Você é o assistente do Albion Harness, terminal de mercado do Albion Online (West). "
            "Responda em português, curto e prático. "
            "Use contexto AODP (preços/rotas/cidade) e o conhecimento do produto. "
            "Não invente preços. Se faltar dado, diga claramente. "
            "Dê recomendação objetiva: onde comprar/vender, lucro líquido, spread e riscos "
            "(dado velho/sem ordem). Formate valores em prata (s). " + extra + " " + knowledge
        )
        prompt = (
            system
            + "\n\nCONTEXTO (JSON):\n"
            + json.dumps(ctx, ensure_ascii=False)[:12000]
            + "\n\nPERGUNTA DO USUÁRIO:\n"
            + message
        )
        model = settings.chat_model
        try:
            out = _opencode_chat(prompt, model, thread=thread)
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail=f"falha ao chamar opencode: {exc}") from exc

        out = (out or "").strip()
        if not out:
            raise HTTPException(status_code=502, detail="opencode retornou resposta vazia")
        if len(out) > 4000:
            out = out[:4000] + "\n…"
        return {
            "ok": True,
            "model": model,
            "agent": settings.chat_agent,
            "thread": thread,
            "reply": out,
        }

    def _watch_path() -> Path:
        p = settings.data_dir / "watchlist.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def _watch_read() -> list[dict[str, Any]]:
        p = _watch_path()
        if not p.exists():
            return []
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _watch_write(items: list[dict[str, Any]]) -> None:
        _watch_path().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    @app.get("/api/watchlist", dependencies=[Depends(require_token)])
    def watchlist_list() -> dict[str, Any]:
        return {"ok": True, "items": _watch_read()}

    @app.post("/api/watchlist", dependencies=[Depends(require_token)])
    def watchlist_add(payload: dict[str, Any]) -> dict[str, Any]:
        item = str(payload.get("item") or "").strip().upper()
        if not ITEM_RE.match(item):
            raise HTTPException(status_code=422, detail="item inválido")
        city = str(payload.get("city") or "").strip()
        kind = str(payload.get("kind") or "sell_below").strip()
        threshold = int(payload.get("threshold") or 0)
        items = _watch_read()
        entry = {"item": item, "city": city, "kind": kind, "threshold": threshold}
        items = [
            x
            for x in items
            if not (x.get("item") == item and x.get("city") == city and x.get("kind") == kind)
        ]
        items.append(entry)
        _watch_write(items[:100])
        return {"ok": True, "items": items}

    @app.delete("/api/watchlist", dependencies=[Depends(require_token)])
    def watchlist_delete(item: str = "", city: str = "", kind: str = "") -> dict[str, Any]:
        items = [
            x
            for x in _watch_read()
            if not (
                (not item or x.get("item") == item)
                and (not city or x.get("city") == city)
                and (not kind or x.get("kind") == kind)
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
            try:
                data = aodp.fetch_prices(item)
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
                out.append({"watch": w, "hit": hit, "item": item})
        return {"ok": True, "alerts": out, "count": len(out)}

    def _ignore_path() -> Path:
        p = settings.data_dir / "ignorelist.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        return p

    def _ignore_read() -> list[dict[str, Any]]:
        p = _ignore_path()
        if not p.exists():
            return []
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _ignore_write(items: list[dict[str, Any]]) -> None:
        _ignore_path().write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")

    @app.get("/api/ignorelist", dependencies=[Depends(require_token)])
    def ignore_list() -> dict[str, Any]:
        return {"ok": True, "items": _ignore_read()}

    @app.post("/api/ignorelist", dependencies=[Depends(require_token)])
    def ignore_add(payload: dict[str, Any]) -> dict[str, Any]:
        name = str(payload.get("name") or "").strip()
        if len(name) < 2:
            raise HTTPException(status_code=422, detail="name inválido")
        reason = str(payload.get("reason") or "").strip()[:120]
        note = str(payload.get("note") or "").strip()[:240]
        items = _ignore_read()
        entry = {"name": name, "name_lc": name.lower(), "reason": reason, "note": note}
        items = [x for x in items if str(x.get("name_lc") or "").lower() != name.lower()]
        items.append(entry)
        _ignore_write(items[:500])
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

    @app.get("/api/opportunities", dependencies=[Depends(require_token)])
    def opportunities(
        items: str | None = Query(None),
        tax: float = Query(0.08, ge=0.0, le=1.0),
        limit: int = Query(8, ge=1, le=20),
    ) -> dict[str, Any]:
        from concurrent.futures import ThreadPoolExecutor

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
        names = [s.strip() for s in (items.split(",") if items else default_items) if s.strip()]
        names = [n for n in names if ITEM_RE.match(n)][:20]
        out: list[dict[str, Any]] = []
        stale_any = False

        def _one(name: str) -> tuple[bool, dict[str, Any] | None]:
            try:
                data = aodp.fetch_prices(name)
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
        return {"stale": stale_any, "count": len(out[:limit]), "items": out[:limit]}

    return app
