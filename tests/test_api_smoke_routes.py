from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return (
            [
                {
                    "unique_name": "T4_BAG",
                    "name_pt": "Bolsa do Adepto",
                    "name_en": "Adept's Bag",
                    "tier": 4,
                    "enchantment": 0,
                    "category": "bags",
                }
            ]
            if len(q) >= 2
            else []
        )

    def browse(self, category=None, tier=None, enchant=None, q=None, limit=500):
        return {"items": [{"unique_name": "T4_BAG"}], "total": 1, "counts": {"all": 1}}

    def get(self, name):
        return {"unique_name": name, "name_pt": name, "tier": 4}


class FakeAodp:
    def __init__(self):
        from albion_harness.cache import Cache

        self.cache = Cache(":memory:")

    def fetch_prices(self, item_id, cities=None, quality=1):
        return {
            "item": item_id,
            "stale": False,
            "fetched_at": 1000.0,
            "cities": [
                {"city": "Lymhurst", "sell_price_min": 900, "buy_price_max": 800, "has_data": True},
                {
                    "city": "Caerleon",
                    "sell_price_min": 1200,
                    "buy_price_max": 1000,
                    "has_data": True,
                },
            ],
        }

    def fetch_history(self, item_id, cities=None, time_scale=6, quality=1):
        return {
            "item": item_id,
            "time_scale": time_scale,
            "stale": False,
            "fetched_at": 1000.0,
            "series": [
                {
                    "city": "Lymhurst",
                    "points": [{"t": "2026-01-01T00:00:00", "price": 100, "count": 1}],
                }
            ],
        }


def _client(tmp_path):
    settings = Settings(
        token="t", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    return TestClient(create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp()))


def test_smoke_health(tmp_path):
    r = _client(tmp_path).get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_smoke_catalog(tmp_path):
    c = _client(tmp_path)
    r = c.get("/api/catalog", headers={"X-Harness-Token": "t"})
    assert r.status_code == 200
    assert "items" in r.json()


def test_smoke_market(tmp_path):
    c = _client(tmp_path)
    r = c.get("/api/prices?item=T4_BAG", headers={"X-Harness-Token": "t"})
    assert r.status_code == 200
    assert r.json()["item"] == "T4_BAG"


def test_smoke_tools(tmp_path):
    c = _client(tmp_path)
    r = c.post(
        "/api/calc",
        json={"kind": "flip", "args": {"buy": 100, "sell": 120, "tax": 0, "setup": 0}},
        headers={"X-Harness-Token": "t"},
    )
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_smoke_watchlist(tmp_path):
    c = _client(tmp_path)
    r = c.get("/api/watchlist", headers={"X-Harness-Token": "t"})
    assert r.status_code == 200
    assert "items" in r.json()


def test_smoke_overlay_state(tmp_path):
    c = _client(tmp_path)
    r = c.get("/api/overlay/state")
    assert r.status_code == 200
    assert r.json()["ok"] is True


def test_smoke_builds(tmp_path):
    c = _client(tmp_path)
    r = c.get("/api/builds", headers={"X-Harness-Token": "t"})
    assert r.status_code == 200
    assert "items" in r.json()


def test_validation_error_has_detail(tmp_path):
    c = _client(tmp_path)
    r = c.get("/api/prices?item=../bad", headers={"X-Harness-Token": "t"})
    assert r.status_code == 422
    assert "detail" in r.json()
