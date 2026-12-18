from __future__ import annotations

import json
import re
import sqlite3
import time
import unicodedata
from collections.abc import Callable
from typing import Any

import httpx

from albion_harness.cache import Cache

ALIASES: dict[str, tuple[str, ...]] = {
    "madeira": ("tronco", "_wood"),
    "madeiras": ("tronco", "_wood"),
    "wood": ("tronco", "_wood"),
    "log": ("tronco", "_wood"),
    "logs": ("tronco", "_wood"),
    "tronco": ("_wood",),
    "pedra": ("_rock",),
    "stone": ("_rock",),
    "minerio": ("_ore",),
    "ore": ("_ore",),
    "couro": ("pelego", "_hide"),
    "pele": ("pelego", "_hide"),
    "leather": ("_hide",),
    "hide": ("_hide",),
    "fibra": ("_fiber",),
    "fiber": ("_fiber",),
    "pocao": ("potion",),
    "potion": ("_potion",),
    "comida": ("meal", "_meal"),
    "meal": ("_meal",),
    "montaria": ("_mount",),
    "mount": ("_mount",),
}


def _norm(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()


SEED_IDS = [
    "T4_MAIN_SWORD",
    "T4_2H_CLAYMORE",
    "T4_2H_DUALSWORD",
    "T4_MAIN_DAGGER",
    "T4_2H_DAGGERPAIR",
    "T4_MAIN_SPEAR",
    "T4_2H_SPEAR",
    "T4_MAIN_AXE",
    "T4_2H_AXE",
    "T4_MAIN_MACE",
    "T4_2H_MACE",
    "T4_MAIN_HAMMER",
    "T4_2H_HAMMER",
    "T4_2H_BOW",
    "T4_2H_CROSSBOW",
    "T4_MAIN_1HCROSSBOW",
    "T4_2H_FIRESTAFF",
    "T4_2H_FROSTSTAFF",
    "T4_2H_CURSEDSTAFF",
    "T4_2H_HOLYSTAFF",
    "T4_2H_NATURESTAFF",
    "T4_2H_ARCANESTAFF",
    "T4_MAIN_HOLYSTAFF",
    "T4_ARMOR_PLATE_SET1",
    "T4_ARMOR_LEATHER_SET1",
    "T4_ARMOR_CLOTH_SET1",
    "T4_SHOES_PLATE_SET1",
    "T4_SHOES_LEATHER_SET1",
    "T4_SHOES_CLOTH_SET1",
    "T4_HEAD_PLATE_SET1",
    "T4_HEAD_LEATHER_SET1",
    "T4_HEAD_CLOTH_SET1",
    "T4_OFF_SHIELD",
    "T4_OFF_TORCH",
    "T5_MAIN_SWORD",
    "T5_2H_CLAYMORE",
    "T5_2H_DUALSWORD",
    "T5_MAIN_DAGGER",
    "T5_2H_DAGGERPAIR",
    "T5_MAIN_SPEAR",
    "T5_2H_SPEAR",
    "T5_MAIN_AXE",
    "T5_2H_AXE",
    "T5_MAIN_MACE",
    "T5_2H_MACE",
    "T5_MAIN_HAMMER",
    "T5_2H_HAMMER",
    "T5_2H_BOW",
    "T5_2H_CROSSBOW",
    "T5_MAIN_1HCROSSBOW",
    "T5_2H_FIRESTAFF",
    "T5_2H_FROSTSTAFF",
    "T5_2H_CURSEDSTAFF",
    "T5_2H_HOLYSTAFF",
    "T5_2H_NATURESTAFF",
    "T5_2H_ARCANESTAFF",
    "T5_MAIN_HOLYSTAFF",
    "T5_ARMOR_PLATE_SET1",
    "T5_ARMOR_LEATHER_SET1",
    "T5_ARMOR_CLOTH_SET1",
    "T5_SHOES_PLATE_SET1",
    "T5_SHOES_LEATHER_SET1",
    "T5_SHOES_CLOTH_SET1",
    "T5_HEAD_PLATE_SET1",
    "T5_HEAD_LEATHER_SET1",
    "T5_HEAD_CLOTH_SET1",
    "T5_OFF_SHIELD",
    "T5_OFF_TORCH",
    "T6_MAIN_SWORD",
    "T6_2H_CLAYMORE",
    "T6_2H_DUALSWORD",
    "T6_MAIN_DAGGER",
    "T6_2H_DAGGERPAIR",
    "T6_MAIN_SPEAR",
    "T6_2H_SPEAR",
    "T6_MAIN_AXE",
    "T6_2H_AXE",
    "T6_MAIN_MACE",
    "T6_2H_MACE",
    "T6_MAIN_HAMMER",
    "T6_2H_HAMMER",
    "T6_2H_BOW",
    "T6_2H_CROSSBOW",
    "T6_MAIN_1HCROSSBOW",
    "T6_2H_FIRESTAFF",
    "T6_2H_FROSTSTAFF",
    "T6_2H_CURSEDSTAFF",
    "T6_2H_HOLYSTAFF",
    "T6_2H_NATURESTAFF",
    "T6_2H_ARCANESTAFF",
    "T6_MAIN_HOLYSTAFF",
    "T6_ARMOR_PLATE_SET1",
    "T6_ARMOR_LEATHER_SET1",
    "T6_ARMOR_CLOTH_SET1",
    "T6_SHOES_PLATE_SET1",
    "T6_SHOES_LEATHER_SET1",
    "T6_SHOES_CLOTH_SET1",
    "T6_HEAD_PLATE_SET1",
    "T6_HEAD_LEATHER_SET1",
    "T6_HEAD_CLOTH_SET1",
    "T6_OFF_SHIELD",
    "T6_OFF_TORCH",
    "T4_BAG",
    "T4_CAPE",
    "T5_BAG",
    "T5_CAPE",
    "T6_BAG",
    "T6_CAPE",
    "T7_BAG",
    "T7_CAPE",
    "T8_BAG",
    "T8_CAPE",
    "T2_WOOD",
    "T2_ORE",
    "T2_HIDE",
    "T2_FIBER",
    "T2_ROCK",
    "T3_WOOD",
    "T3_ORE",
    "T3_HIDE",
    "T3_FIBER",
    "T3_ROCK",
    "T4_WOOD",
    "T4_ORE",
    "T4_HIDE",
    "T4_FIBER",
    "T4_ROCK",
    "T5_WOOD",
    "T5_ORE",
    "T5_HIDE",
    "T5_FIBER",
    "T5_ROCK",
    "T6_WOOD",
    "T6_ORE",
    "T6_HIDE",
    "T6_FIBER",
    "T6_ROCK",
    "T7_WOOD",
    "T7_ORE",
    "T7_HIDE",
    "T7_FIBER",
    "T7_ROCK",
    "T8_WOOD",
    "T8_ORE",
    "T8_HIDE",
    "T8_FIBER",
    "T8_ROCK",
    "T2_POTION_HEAL",
    "T4_POTION_HEAL",
    "T4_POTION_ENERGY",
    "T6_POTION_HEAL",
    "T8_POTION_HEAL",
    "T6_POTION_ENERGY",
    "T8_POTION_ENERGY",
    "T2_MEAL_STEW",
    "T4_MEAL_STEW",
    "T6_MEAL_STEW",
    "T8_MEAL_STEW",
    "T4_MOUNT_HORSE",
    "T4_MOUNT_OX",
    "T5_MOUNT_HORSE",
    "T5_MOUNT_OX",
    "T6_MOUNT_HORSE",
    "T6_MOUNT_OX",
    "T4_WOOD_LEVEL1",
    "T4_ORE_LEVEL1",
    "T4_HIDE_LEVEL1",
    "T4_FIBER_LEVEL1",
    "T4_ROCK_LEVEL1",
    "T4_WOOD_LEVEL2",
    "T4_ORE_LEVEL2",
    "T4_HIDE_LEVEL2",
    "T4_FIBER_LEVEL2",
    "T4_ROCK_LEVEL2",
    "T4_WOOD_LEVEL3",
    "T4_ORE_LEVEL3",
    "T4_HIDE_LEVEL3",
    "T4_FIBER_LEVEL3",
    "T4_ROCK_LEVEL3",
    "T5_WOOD_LEVEL1",
    "T5_ORE_LEVEL1",
    "T5_HIDE_LEVEL1",
    "T5_FIBER_LEVEL1",
    "T5_ROCK_LEVEL1",
    "T5_WOOD_LEVEL2",
    "T5_ORE_LEVEL2",
    "T5_HIDE_LEVEL2",
    "T5_FIBER_LEVEL2",
    "T5_ROCK_LEVEL2",
    "T5_WOOD_LEVEL3",
    "T5_ORE_LEVEL3",
    "T5_HIDE_LEVEL3",
    "T5_FIBER_LEVEL3",
    "T5_ROCK_LEVEL3",
    "T6_WOOD_LEVEL1",
    "T6_ORE_LEVEL1",
    "T6_HIDE_LEVEL1",
    "T6_FIBER_LEVEL1",
    "T6_ROCK_LEVEL1",
    "T6_WOOD_LEVEL2",
    "T6_ORE_LEVEL2",
    "T6_HIDE_LEVEL2",
    "T6_FIBER_LEVEL2",
    "T6_ROCK_LEVEL2",
    "T6_WOOD_LEVEL3",
    "T6_ORE_LEVEL3",
    "T6_HIDE_LEVEL3",
    "T6_FIBER_LEVEL3",
    "T6_ROCK_LEVEL3",
    "T7_WOOD_LEVEL1",
    "T7_ORE_LEVEL1",
    "T7_HIDE_LEVEL1",
    "T7_FIBER_LEVEL1",
    "T7_ROCK_LEVEL1",
    "T7_WOOD_LEVEL2",
    "T7_ORE_LEVEL2",
    "T7_HIDE_LEVEL2",
    "T7_FIBER_LEVEL2",
    "T7_ROCK_LEVEL2",
    "T7_WOOD_LEVEL3",
    "T7_ORE_LEVEL3",
    "T7_HIDE_LEVEL3",
    "T7_FIBER_LEVEL3",
    "T7_ROCK_LEVEL3",
    "T8_WOOD_LEVEL1",
    "T8_ORE_LEVEL1",
    "T8_HIDE_LEVEL1",
    "T8_FIBER_LEVEL1",
    "T8_ROCK_LEVEL1",
    "T8_WOOD_LEVEL2",
    "T8_ORE_LEVEL2",
    "T8_HIDE_LEVEL2",
    "T8_FIBER_LEVEL2",
    "T8_ROCK_LEVEL2",
    "T8_WOOD_LEVEL3",
    "T8_ORE_LEVEL3",
    "T8_HIDE_LEVEL3",
    "T8_FIBER_LEVEL3",
    "T8_ROCK_LEVEL3",
]


def _strip_enchant(unique_name: str) -> str:
    return unique_name.split("@", 1)[0]


def _row_to_dict(row: tuple[Any, ...]) -> dict[str, Any]:
    keys = (
        "unique_name",
        "base_name",
        "name_pt",
        "name_en",
        "tier",
        "enchantment",
        "category",
    )
    return dict(zip(keys, row, strict=False))


CATEGORY_GROUPS: dict[str, tuple[str, ...]] = {
    "weapons": (
        "sword",
        "dagger",
        "spear",
        "axe",
        "mace",
        "hammer",
        "bow",
        "crossbow",
        "firestaff",
        "froststaff",
        "cursestaff",
        "holystaff",
        "naturestaff",
        "arcanestaff",
    ),
    "armor": (
        "plate_armor",
        "plate_helmet",
        "plate_shoes",
        "leather_armor",
        "leather_helmet",
        "leather_shoes",
        "cloth_armor",
        "cloth_helmet",
        "cloth_shoes",
    ),
    "offhand": ("torchtype", "shieldtype"),
    "bags": ("bags",),
    "capes": ("accessoires_capes_capes",),
    "resources": ("resources",),
    "potions": ("potions",),
    "food": ("food",),
    "mounts": ("basemounts",),
}


class Catalog:
    def __init__(
        self,
        cache: Cache,
        client: httpx.Client,
        base_url: str = "https://gameinfo.albiononline.com",
        min_interval: float = 0.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ) -> None:
        self.cache = cache
        self.path = cache.path
        self.client = client
        self.base_url = base_url.rstrip("/")
        self.min_interval = min_interval
        self._sleep = sleep
        self._clock = clock
        self._last_call = 0.0
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS items ("
                "unique_name TEXT PRIMARY KEY, base_name TEXT NOT NULL, "
                "name_pt TEXT, name_en TEXT, tier INTEGER, enchantment INTEGER, "
                "category TEXT, fetched_at REAL)"
            )

    def refresh_item(self, unique_name: str, force: bool = False) -> list[dict[str, Any]]:
        base = _strip_enchant(unique_name).upper()
        if not force:
            variants = self._variants_of(base)
            if variants:
                return variants
        url = f"{self.base_url}/api/gameinfo/items/{base}/data"
        try:
            data = self._get_data(url)
        except (httpx.HTTPError, ValueError):
            return []
        names = data.get("localizedNames") or {}
        name_pt = names.get("PT-BR") or names.get("EN-US") or base
        name_en = names.get("EN-US") or base
        tier = int(data.get("tier") or 0)
        category = data.get("categoryId") or ""
        variants = [base]
        for ench in (data.get("enchantments") or {}).get("enchantments") or []:
            lvl = ench.get("enchantmentLevel")
            if lvl:
                variants.append(f"{base}@{lvl}")

        now = self._clock()
        with sqlite3.connect(self.path) as conn:
            for variant in variants:
                enchantment = int(variant.split("@", 1)[1]) if "@" in variant else 0
                conn.execute(
                    "INSERT INTO items(unique_name, base_name, name_pt, name_en, tier, "
                    "enchantment, category, fetched_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?) "
                    "ON CONFLICT(unique_name) DO UPDATE SET base_name=excluded.base_name, "
                    "name_pt=excluded.name_pt, name_en=excluded.name_en, tier=excluded.tier, "
                    "enchantment=excluded.enchantment, category=excluded.category, "
                    "fetched_at=excluded.fetched_at",
                    (variant, base, name_pt, name_en, tier, enchantment, category, now),
                )
        return [self.get(v) for v in variants if self.get(v)]

    def _get_data(self, url: str) -> dict[str, Any]:
        for attempt in range(2):
            wait = self.min_interval - (self._clock() - self._last_call)
            if wait > 0:
                self._sleep(wait)
            self._last_call = self._clock()
            response = self.client.get(url, timeout=15.0)
            if response.status_code == 429 and attempt == 0:
                self._sleep(65.0)
                continue
            response.raise_for_status()
            return response.json()
        raise httpx.HTTPError("rate limited")

    def _variants_of(self, base: str) -> list[dict[str, Any]]:
        with sqlite3.connect(self.path) as conn:
            rows = conn.execute(
                "SELECT unique_name FROM items WHERE base_name = ? ORDER BY enchantment",
                (base,),
            ).fetchall()
        return [self.get(r[0]) for r in rows if self.get(r[0])]

    def get(self, unique_name: str) -> dict[str, Any] | None:
        with sqlite3.connect(self.path) as conn:
            row = conn.execute(
                "SELECT unique_name, base_name, name_pt, name_en, tier, enchantment, category "
                "FROM items WHERE unique_name = ?",
                (unique_name,),
            ).fetchone()
        return _row_to_dict(row) if row else None

    def ensure(self, unique_name: str) -> dict[str, Any] | None:
        existing = self.get(unique_name)
        if existing is not None:
            return existing
        self.refresh_item(unique_name)
        return self.get(unique_name)

    def search(self, q: str, limit: int = 25) -> list[dict[str, Any]]:
        raw = _norm((q or "").strip())
        if len(raw) < 2:
            return []
        raw = re.sub(r"\btier\s+([1-8])\b", r"t\1", raw)
        tier: int | None = None
        tokens: list[str] = []
        for tok in raw.split():
            m = re.fullmatch(r"t(?:ier)?([1-8])", tok)
            if m:
                tier = int(m.group(1))
                continue
            if re.fullmatch(r"[1-8]", tok) and len(raw.split()) > 1:
                tier = int(tok)
                continue
            tokens.append(tok)
        if not tokens and tier is None:
            return []
        with sqlite3.connect(self.path) as conn:
            rows = conn.execute(
                "SELECT unique_name, base_name, name_pt, name_en, tier, enchantment, category "
                "FROM items ORDER BY tier, unique_name"
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            if tier is not None and r[4] != tier:
                continue
            hay = " ".join((_norm(r[2] or ""), _norm(r[3] or ""), _norm(r[0] or "")))
            ok = True
            for tok in tokens:
                alts = {tok} | {_norm(a) for a in ALIASES.get(tok, ())}
                if not any(a in hay for a in alts):
                    ok = False
                    break
            if not ok:
                continue
            out.append(_row_to_dict(r))
            if len(out) >= limit:
                break
        return out

    def sync(self, ids: list[str] | None = None) -> int:
        count = 0
        for base in ids or SEED_IDS:
            items = self.refresh_item(base)
            count += len(items)
        return count

    def find_by_name(self, q: str, limit: int = 10) -> list[dict[str, Any]]:
        return self.search(q, limit=limit)

    def browse(
        self,
        category: str | None = None,
        tier: int | None = None,
        enchant: int | None = None,
        q: str | None = None,
        limit: int = 500,
    ) -> dict[str, Any]:
        clauses: list[str] = []
        params: list[Any] = []
        if tier is not None:
            clauses.append("tier = ?")
            params.append(tier)
        if enchant is not None:
            clauses.append("enchantment = ?")
            params.append(enchant)
        where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        with sqlite3.connect(self.path) as conn:
            rows = conn.execute(
                "SELECT unique_name, base_name, name_pt, name_en, tier, enchantment, category "
                "FROM items" + where + " ORDER BY tier, base_name, enchantment",
                params,
            ).fetchall()
        needle = _norm((q or "").strip())
        cat_groups: dict[str, tuple[str, ...]] = {
            **CATEGORY_GROUPS,
            **{name: (name,) for name in {r[6] for r in rows if r[6]}},
        }
        counts: dict[str, int] = {"all": 0}
        filtered: list[dict[str, Any]] = []
        for r in rows:
            item = _row_to_dict(r)
            if needle:
                hay = _norm(" ".join((r[2] or "", r[3] or "", r[0] or "")))
                if needle not in hay:
                    continue
            counts["all"] += 1
            for group, cats in CATEGORY_GROUPS.items():
                if r[6] in cats:
                    counts[group] = counts.get(group, 0) + 1
            if category:
                cats = cat_groups.get(category, (category,))
                if r[6] not in cats:
                    continue
            filtered.append(item)
        return {"items": filtered[:limit], "total": counts["all"], "counts": counts}


def dump_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2)
