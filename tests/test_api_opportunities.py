from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return []

    def get(self, name):
        return {"name_pt": name, "name_en": name, "tier": 4, "enchantment": 0}


class FakeAodp:
    def __init__(self):
        from albion_harness.cache import Cache

        self.cache = Cache(":memory:")
        self.calls = []

    def fetch_prices(self, item, quality=1):
        self.calls.append((item, quality))
        return {
            "item": item,
            "quality": quality,
            "stale": False,
            "cities": [
                {"city": "Lymhurst", "sell_price_min": 1000, "buy_price_max": 0},
                {"city": "Caerleon", "sell_price_min": 0, "buy_price_max": 1500},
            ],
        }


def test_opportunities_accepts_quality_and_returns_it(tmp_path):
    settings = Settings(
        token="",
        port=8765,
        price_ttl=300,
        db_path=tmp_path / "h.db",
        data_dir=tmp_path,
    )
    aodp = FakeAodp()
    app = create_app(settings, catalog=FakeCatalog(), aodp=aodp)
    c = TestClient(app)

    r = c.get("/api/opportunities?items=T4_BAG&quality=3&limit=5")
    assert r.status_code == 200
    body = r.json()
    assert body["quality"] == 3
    assert body["items"][0]["quality"] == 3
    assert aodp.calls[0] == ("T4_BAG", 3)
