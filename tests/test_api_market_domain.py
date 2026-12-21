from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return []

    def get(self, name):
        return {"unique_name": name, "name_pt": name, "tier": 4}


class FakeAodp:
    def __init__(self):
        from albion_harness.cache import Cache

        self.cache = Cache(":memory:")
        self.calls: list[tuple] = []

    def fetch_prices(self, item_id, cities=None, quality=1):
        self.calls.append(("prices", item_id, quality))
        return {
            "item": item_id,
            "stale": False,
            "fetched_at": 1000.0,
            "cities": [
                {
                    "city": "Lymhurst",
                    "sell_price_min": 900,
                    "buy_price_max": 800,
                    "has_data": True,
                    "quality": quality,
                },
                {
                    "city": "Caerleon",
                    "sell_price_min": 1200,
                    "buy_price_max": 1000,
                    "has_data": True,
                    "quality": quality,
                },
            ],
        }

    def fetch_history(self, item_id, cities=None, time_scale=6, quality=1):
        self.calls.append(("history", item_id, quality))
        return {
            "item": item_id,
            "time_scale": time_scale,
            "stale": False,
            "fetched_at": 1000.0,
            "series": [],
        }


def make_client(tmp_path):
    settings = Settings(
        token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    return TestClient(app), app


def test_prices_normalizes_item_without_enchant(tmp_path):
    c, app = make_client(tmp_path)
    r = c.get("/api/prices", params={"item": "t4_bag", "quality": 1})
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T4_BAG"
    assert body["quality"] == 1
    assert body["enchant"] == 0
    assert ("prices", "T4_BAG", 1) in app.state.aodp.calls


def test_prices_accepts_enchant_and_quality(tmp_path):
    c, app = make_client(tmp_path)
    r = c.get("/api/prices", params={"item": "T4_SWORD@1", "quality": 3})
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T4_SWORD@1"
    assert body["quality"] == 3
    assert body["enchant"] == 1
    assert body["tier"] == 4
    assert ("prices", "T4_SWORD@1", 3) in app.state.aodp.calls


def test_history_accepts_enchant_and_quality(tmp_path):
    c, app = make_client(tmp_path)
    r = c.get("/api/history", params={"item": "T5_BAG@2", "quality": 4, "time_scale": 6})
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T5_BAG@2"
    assert body["quality"] == 4
    assert body["enchant"] == 2
    assert ("history", "T5_BAG@2", 4) in app.state.aodp.calls


def test_flip_uses_normalized_quality(tmp_path):
    c, app = make_client(tmp_path)
    r = c.get("/api/flip", params={"item": "t6_hide@3", "quality": 2})
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T6_HIDE@3"
    assert body["quality"] == 2
    assert body["enchant"] == 3
    assert ("prices", "T6_HIDE@3", 2) in app.state.aodp.calls


def test_watchlist_and_alerts_use_same_quality(tmp_path):
    c, app = make_client(tmp_path)
    r = c.post(
        "/api/watchlist",
        json={
            "item": "T4_BAG@1",
            "city": "Lymhurst",
            "kind": "sell_below",
            "threshold": 1000,
            "quality": 2,
        },
    )
    assert r.status_code == 200
    item = r.json()["items"][0]
    assert item["item"] == "T4_BAG@1"
    assert item["quality"] == 2

    r = c.get("/api/alerts")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 1
    assert body["alerts"][0]["watch"]["quality"] == 2
    # price fetch used quality 2
    assert ("prices", "T4_BAG@1", 2) in app.state.aodp.calls


def test_invalid_quality_rejected(tmp_path):
    c, _ = make_client(tmp_path)
    r = c.get("/api/prices", params={"item": "T4_BAG", "quality": 6})
    assert r.status_code == 422
    detail = r.json()["detail"]
    text = detail if isinstance(detail, str) else str(detail)
    assert "quality" in text.lower()
