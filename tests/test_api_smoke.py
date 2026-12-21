from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return [
            {
                "unique_name": "T4_BAG",
                "name_pt": "Bag",
                "name_en": "Bag",
                "tier": 4,
                "enchantment": 0,
            }
        ]

    def get(self, name):
        return {
            "unique_name": name,
            "name_pt": name,
            "name_en": name,
            "tier": 4,
            "enchantment": 0,
        }

    def browse(self, category=None, tier=None, enchant=None, q=None, limit=500):
        items = self.search(q or "", limit=limit)
        return {
            "items": items,
            "total": len(items),
            "count": len(items),
            "counts": {"all": len(items)},
        }


class FakeAodp:
    def __init__(self):
        from albion_harness.cache import Cache

        self.cache = Cache(":memory:")

    def fetch_prices(self, item, cities=None, quality=1):
        return {
            "item": item,
            "quality": quality,
            "stale": False,
            "fetched_at": 0,
            "cities": [
                {
                    "city": "Lymhurst",
                    "sell_price_min": 1000,
                    "sell_price_min_date": "",
                    "buy_price_max": 800,
                    "buy_price_max_date": "",
                }
            ],
        }


def test_smoke_api_flow_no_external_network(tmp_path):
    settings = Settings(
        token="",
        port=8765,
        price_ttl=300,
        db_path=tmp_path / "h.db",
        data_dir=tmp_path,
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    c = TestClient(app)

    # health
    r = c.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["db"]["accessible"] is True

    # catalog
    r = c.get("/api/catalog?q=bag&limit=5")
    assert r.status_code == 200
    assert isinstance(r.json().get("items"), list)

    # prices (mocked, no external network)
    r = c.get("/api/prices?item=T4_BAG&quality=1")
    assert r.status_code == 200
    assert r.json()["item"] == "T4_BAG"

    # market top (mocked)
    r = c.get("/api/market/top?item=T4_BAG&quality=1&limit=5")
    assert r.status_code == 200
    body = r.json()
    assert body.get("item") == "T4_BAG" or "cities" in body or "prices" in body

    # watchlist CRUD
    payload = {
        "item": "T4_BAG",
        "city": "Lymhurst",
        "kind": "sell_below",
        "threshold": 1,
        "quality": 1,
    }
    r = c.post("/api/watchlist", json=payload)
    assert r.status_code == 200 and r.json()["ok"] is True
    r = c.get("/api/watchlist")
    assert any(x.get("item") == "T4_BAG" for x in r.json().get("items", []))
    r = c.delete(
        "/api/watchlist",
        params={"item": "T4_BAG", "city": "Lymhurst", "kind": "sell_below", "quality": 1},
    )
    assert r.status_code == 200 and r.json()["ok"] is True

    # chat disabled contract
    r = c.post("/api/chat", json={"message": "ping", "thread": "geral"})
    assert r.status_code in (200, 503)

    # overlay state
    r = c.post(
        "/api/overlay/state",
        json={"version": 1, "status": "live", "city": "Lymhurst", "item": "T4_BAG", "lines": []},
    )
    assert r.status_code == 200 and r.json()["ok"] is True
    r = c.get("/api/overlay/state")
    assert r.status_code == 200
    assert r.json()["status"] == "live"
