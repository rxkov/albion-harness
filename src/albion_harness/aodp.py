from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

import httpx

from albion_harness.cache import Cache

CITIES = [
    "Caerleon",
    "Bridgewatch",
    "Fort Sterling",
    "Lymhurst",
    "Martlock",
    "Thetford",
    "Brecilien",
    "Black Market",
]


class UpstreamError(RuntimeError):
    """AODP could not be reached and no cached data is available."""


def parse_prices(raw: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in raw:
        sell = int(row.get("sell_price_min") or 0)
        buy = int(row.get("buy_price_max") or 0)
        out.append(
            {
                "city": row.get("city", ""),
                "quality": int(row.get("quality") or 1),
                "sell_price_min": sell,
                "buy_price_max": buy,
                "sell_price_min_date": row.get("sell_price_min_date", ""),
                "buy_price_max_date": row.get("buy_price_max_date", ""),
                "has_data": bool(sell > 0 or buy > 0),
            }
        )
    return out


class AodpClient:
    def __init__(
        self,
        base_url: str,
        cache: Cache,
        ttl: int = 300,
        client: httpx.Client | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
        min_interval: float = 0.75,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.cache = cache
        self.ttl = ttl
        self.client = client or httpx.Client(timeout=15.0)
        self._sleep = sleep
        self.clock = clock
        self.min_interval = min_interval
        self._last_call = 0.0

    def fetch_prices(
        self,
        item_id: str,
        cities: list[str] | None = None,
        quality: int = 1,
    ) -> dict[str, Any]:
        city_list = cities or CITIES
        key = f"prices:{item_id}:{','.join(city_list)}:{quality}"
        cached = self.cache.get(key)
        if cached is not None and cached[1]:
            return {**cached[0], "stale": False}

        try:
            raw = self._get(item_id, city_list, quality)
        except Exception as exc:  # noqa: BLE001 - any upstream failure degrades to cache
            if cached is not None:
                return {**cached[0], "stale": True}
            raise UpstreamError(str(exc)) from exc

        payload = {
            "item": item_id,
            "cities": [c for c in parse_prices(raw) if c["city"] in set(city_list)],
            "fetched_at": self.clock(),
        }
        self.cache.set(key, payload, self.ttl)
        return {**payload, "stale": False}

    def fetch_history(
        self,
        item_id: str,
        cities: list[str] | None = None,
        time_scale: int = 6,
        quality: int = 1,
    ) -> dict[str, Any]:
        city_list = cities or CITIES
        key = f"history:{item_id}:{','.join(city_list)}:{time_scale}:{quality}"
        cached = self.cache.get(key)
        if cached is not None and cached[1]:
            return {**cached[0], "stale": False}
        try:
            raw = self._get_history(item_id, city_list, time_scale, quality)
        except Exception as exc:  # noqa: BLE001 - any upstream failure degrades to cache
            if cached is not None:
                return {**cached[0], "stale": True}
            raise UpstreamError(str(exc)) from exc
        series = []
        for row in raw:
            city = row.get("location") or row.get("city") or ""
            if city not in set(city_list):
                continue
            points = [
                {
                    "t": p.get("timestamp", ""),
                    "price": p.get("avg_price") or 0,
                    "count": p.get("item_count") or 0,
                }
                for p in (row.get("data") or [])
                if p.get("timestamp")
            ]
            series.append({"city": city, "points": points})
        payload = {
            "item": item_id,
            "time_scale": time_scale,
            "series": series,
            "fetched_at": self.clock(),
        }
        self.cache.set(key, payload, max(self.ttl, 600))
        return {**payload, "stale": False}

    def _throttle(self) -> None:
        now = self.clock()
        wait = self.min_interval - (now - self._last_call)
        if wait > 0:
            self._sleep(wait)
        self._last_call = self.clock()

    def _get_history(
        self, item_id: str, cities: list[str], time_scale: int, quality: int
    ) -> list[dict[str, Any]]:
        self._throttle()
        response = self.client.get(
            f"{self.base_url}/api/v2/stats/history/{item_id}.json",
            params={
                "locations": ",".join(cities),
                "qualities": str(quality),
                "time-scale": str(time_scale),
            },
            headers={
                "Accept-Encoding": "gzip",
                "User-Agent": "albion-harness/0.1 (local personal tool)",
            },
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise UpstreamError("resposta inesperada do AODP")
        return data

    def _get(self, item_id: str, cities: list[str], quality: int) -> list[dict[str, Any]]:
        self._throttle()
        response = self.client.get(
            f"{self.base_url}/api/v2/stats/prices/{item_id}.json",
            params={"locations": ",".join(cities), "qualities": str(quality)},
            headers={
                "Accept-Encoding": "gzip",
                "User-Agent": "albion-harness/0.1 (local personal tool)",
            },
        )
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise UpstreamError("resposta inesperada do AODP")
        return data
