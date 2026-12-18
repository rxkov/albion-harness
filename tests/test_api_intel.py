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
        self.cache = __import__("albion_harness.cache", fromlist=["Cache"]).Cache(":memory:")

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


def make_client(tmp_path):
    settings = Settings(
        token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    return TestClient(app)


def test_watchlist_crud(tmp_path):
    c = make_client(tmp_path)
    r = c.post(
        "/api/watchlist",
        json={"item": "T4_BAG", "city": "Lymhurst", "kind": "sell_below", "threshold": 1000},
    )
    assert r.status_code == 200
    assert r.json()["items"][0]["item"] == "T4_BAG"
    r = c.get("/api/watchlist")
    assert r.status_code == 200
    assert len(r.json()["items"]) == 1
    r = c.delete("/api/watchlist", params={"item": "T4_BAG"})
    assert r.status_code == 200
    assert r.json()["items"] == []


def test_alerts_hit(tmp_path):
    c = make_client(tmp_path)
    c.post(
        "/api/watchlist",
        json={"item": "T4_BAG", "city": "Lymhurst", "kind": "sell_below", "threshold": 1000},
    )
    r = c.get("/api/alerts")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 1
    assert body["alerts"][0]["hit"]["city"] == "Lymhurst"


def test_alerts_no_hit(tmp_path):
    c = make_client(tmp_path)
    c.post(
        "/api/watchlist",
        json={"item": "T4_BAG", "city": "Lymhurst", "kind": "sell_below", "threshold": 100},
    )
    r = c.get("/api/alerts")
    assert r.status_code == 200
    assert r.json()["count"] == 0


def test_ignorelist_crud(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/ignorelist", json={"name": "Ganker01", "reason": "hostil", "note": "red zone"})
    assert r.status_code == 200
    assert r.json()["items"][0]["name"] == "Ganker01"
    r = c.get("/api/ignorelist")
    assert r.status_code == 200
    assert len(r.json()["items"]) == 1
    r = c.delete("/api/ignorelist", params={"name": "ganker01"})
    assert r.status_code == 200
    assert r.json()["items"] == []
