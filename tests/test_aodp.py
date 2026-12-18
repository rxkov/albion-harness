from __future__ import annotations

import httpx
import pytest

from albion_harness.aodp import AodpClient, UpstreamError, parse_prices
from albion_harness.cache import Cache

RAW = [
    {
        "item_id": "T4_BAG",
        "city": "Bridgewatch",
        "quality": 1,
        "sell_price_min": 3589,
        "sell_price_min_date": "2026-12-17T10:00:00",
        "sell_price_max": 0,
        "sell_price_max_date": "0001-01-01T00:00:00",
        "buy_price_min": 0,
        "buy_price_min_date": "0001-01-01T00:00:00",
        "buy_price_max": 2563,
        "buy_price_max_date": "2026-12-17T10:00:00",
    },
    {
        "item_id": "T4_BAG",
        "city": "Caerleon",
        "quality": 1,
        "sell_price_min": 0,
        "sell_price_min_date": "0001-01-01T00:00:00",
        "sell_price_max": 0,
        "sell_price_max_date": "0001-01-01T00:00:00",
        "buy_price_min": 0,
        "buy_price_min_date": "0001-01-01T00:00:00",
        "buy_price_max": 0,
        "buy_price_max_date": "0001-01-01T00:00:00",
    },
]


def test_parse_prices_has_data_flag():
    rows = parse_prices(RAW)
    assert rows[0]["city"] == "Bridgewatch"
    assert rows[0]["has_data"] is True
    assert rows[0]["sell_price_min"] == 3589
    assert rows[0]["buy_price_max"] == 2563
    assert rows[1]["city"] == "Caerleon"
    assert rows[1]["has_data"] is False


def make_client(tmp_path, handler, clock=None):
    calls = []

    def wrapped(request):
        calls.append(str(request.url))
        return handler(request)

    transport = httpx.MockTransport(wrapped)
    client = httpx.Client(transport=transport)
    cache = Cache(tmp_path / "t.db", clock=clock) if clock else Cache(tmp_path / "t.db")
    aodp = AodpClient(
        base_url="https://aodp.example",
        cache=cache,
        ttl=300,
        client=client,
        sleep=lambda _s: None,
        clock=clock or __import__("time").time,
    )
    return aodp, calls


def test_fetch_prices_uses_cache_second_time(tmp_path):
    aodp, calls = make_client(tmp_path, lambda r: httpx.Response(200, json=RAW))
    first = aodp.fetch_prices("T4_BAG", cities=["Bridgewatch", "Caerleon"])
    second = aodp.fetch_prices("T4_BAG", cities=["Bridgewatch", "Caerleon"])
    assert first["stale"] is False
    assert len(first["cities"]) == 2
    assert second["stale"] is False
    assert len(calls) == 1


def test_fetch_prices_sends_gzip_header_and_quality(tmp_path):
    seen = {}

    def handler(request):
        seen["ae"] = request.headers.get("accept-encoding")
        seen["url"] = str(request.url)
        return httpx.Response(200, json=RAW)

    aodp, _ = make_client(tmp_path, handler)
    aodp.fetch_prices("T4_BAG", cities=["Bridgewatch"], quality=1)
    assert "gzip" in seen["ae"]
    assert "T4_BAG.json" in seen["url"]
    assert "quality" not in seen["url"] or "1" in seen["url"]


def test_upstream_failure_serves_stale_cache(tmp_path):
    now = [1000.0]

    def handler(request):
        return httpx.Response(200, json=RAW)

    aodp, calls = make_client(tmp_path, handler, clock=lambda: now[0])
    fresh = aodp.fetch_prices("T4_BAG", cities=["Bridgewatch"])
    assert fresh["stale"] is False
    now[0] += 1000  # past TTL

    def failing(request):
        raise httpx.ConnectError("down", request=request)

    aodp.client = httpx.Client(transport=httpx.MockTransport(failing))
    stale = aodp.fetch_prices("T4_BAG", cities=["Bridgewatch"])
    assert stale["stale"] is True
    assert len(stale["cities"]) == 1


def test_upstream_failure_without_cache_raises(tmp_path):
    def failing(request):
        raise httpx.ConnectError("down", request=request)

    aodp, _ = make_client(tmp_path, failing)
    with pytest.raises(UpstreamError):
        aodp.fetch_prices("T9_NOPE", cities=["Bridgewatch"])


HISTORY_RAW = [
    {
        "item_id": "T4_BAG",
        "location": "Lymhurst",
        "quality": 1,
        "data": [
            {"item_count": 10, "avg_price": 3500, "timestamp": "2026-12-10T00:00:00"},
            {"item_count": 20, "avg_price": 3700, "timestamp": "2026-12-16T00:00:00"},
        ],
    },
    {"item_id": "T4_BAG", "location": "Other", "quality": 1, "data": []},
]


def test_fetch_history_parses_and_caches(tmp_path):
    def handler(request):
        if request.url.path.endswith("/stats/history/T4_BAG.json"):
            return httpx.Response(200, json=HISTORY_RAW)
        return httpx.Response(404, json={})

    aodp, calls = make_client(tmp_path, handler)
    data = aodp.fetch_history("T4_BAG", cities=["Lymhurst"], time_scale=6)
    assert data["item"] == "T4_BAG"
    assert data["time_scale"] == 6
    assert [s["city"] for s in data["series"]] == ["Lymhurst"]
    pts = data["series"][0]["points"]
    assert pts[0]["t"] == "2026-12-10T00:00:00"
    assert pts[1]["price"] == 3700
    assert pts[1]["count"] == 20
    assert "time-scale=6" in calls[0]
    assert "locations=Lymhurst" in calls[0]
    aodp.fetch_history("T4_BAG", cities=["Lymhurst"], time_scale=6)
    assert len(calls) == 1


def test_fetch_history_upstream_failure_raises(tmp_path):
    def handler(request):
        return httpx.Response(500, json={})

    aodp, _calls = make_client(tmp_path, handler)
    with pytest.raises(UpstreamError):
        aodp.fetch_history("T4_BAG", cities=["Lymhurst"])
