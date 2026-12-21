from __future__ import annotations

from typing import Any

import httpx
from fastapi import HTTPException


def price_item_avg(aodp, item_id: str, city: str) -> int:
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


def equip_value(aodp, equipment: dict[str, Any], city: str) -> dict[str, Any]:
    total = 0
    parts = []
    for slot, it in (equipment or {}).items():
        if not isinstance(it, dict):
            continue
        t = str(it.get("Type") or "").strip()
        if not t:
            continue
        p = price_item_avg(aodp, t, city)
        total += p
        parts.append({"slot": slot, "type": t, "price": p})
    return {"total": total, "parts": parts}


def gi_get(settings, path: str) -> dict[str, Any] | list[Any] | None:
    url = f"{settings.gameinfo_base.rstrip('/')}/api/gameinfo{path}"
    try:
        r = httpx.get(url, timeout=10.0, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return None
        return r.json()
    except Exception:
        return None


def player_scan_impl(settings, aodp, name: str, city: str = "") -> dict[str, Any]:
    name = name.strip()
    if not name:
        raise HTTPException(status_code=422, detail="name vazio")
    from urllib.parse import quote

    data = gi_get(settings, f"/search?q={quote(name)}") or {}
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
    detail = gi_get(settings, f"/players/{pid}") if pid else {}
    if not isinstance(detail, dict):
        detail = {}
    equip: dict[str, Any] = {}
    inv: list[Any] = []
    last = None
    if pid:
        kills = gi_get(settings, f"/players/{pid}/deaths")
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
    val = equip_value(aodp, equip, city)
    inv_total = 0
    for it in inv:
        if isinstance(it, dict):
            t = str(it.get("Type") or "")
            if t:
                inv_total += price_item_avg(aodp, t, city)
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
