from __future__ import annotations

import time
from typing import Any

import httpx
from fastapi import Depends, HTTPException, Query, Request

from albion_harness.aodp import UpstreamError
from albion_harness.api.player_scan import player_scan_impl


def register(app, require_token):
    settings = app.state.settings
    aodp = app.state.aodp

    @app.get("/api/player", dependencies=[Depends(require_token)])
    def player_scan(name: str = Query(..., min_length=2), city: str = "") -> dict[str, Any]:
        return player_scan_impl(settings, aodp, name, city)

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

