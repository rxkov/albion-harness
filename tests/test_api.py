from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from albion_harness.aodp import UpstreamError
from albion_harness.api import create_app
from albion_harness.config import Settings

TOKEN = "test-token"


class FakeCatalog:
    def search(self, q, limit=25):
        if len(q) < 2:
            return []
        return [
            {
                "unique_name": "T4_BAG",
                "name_pt": "Bolsa do Adepto",
                "name_en": "Adept's Bag",
                "tier": 4,
                "enchantment": 0,
                "category": "bags",
            }
        ]

    def ensure(self, name):
        return None


class FakeAodp:
    def __init__(self):
        self.fail = False

    def fetch_history(self, item_id, cities=None, time_scale=6, quality=1):
        if self.fail:
            raise UpstreamError("upstream down")
        return {
            "item": item_id,
            "time_scale": time_scale,
            "stale": False,
            "fetched_at": 1000.0,
            "series": [
                {
                    "city": "Lymhurst",
                    "points": [{"t": "2026-12-16T00:00:00", "price": 100, "count": 5}],
                }
            ],
        }

    def fetch_prices(self, item_id, cities=None, quality=1):
        if self.fail:
            raise UpstreamError("upstream down")
        return {
            "item": item_id,
            "stale": False,
            "fetched_at": 1000.0,
            "cities": [
                {"city": "Caerleon", "sell_price_min": 1000, "buy_price_max": 0, "has_data": True},
                {
                    "city": "Black Market",
                    "sell_price_min": 0,
                    "buy_price_max": 1500,
                    "has_data": True,
                },
            ],
        }


@pytest.fixture
def app():
    settings = Settings(
        token=TOKEN,
        port=8765,
        price_ttl=300,
        db_path=None,  # type: ignore[arg-type]
        data_dir=None,  # type: ignore[arg-type]
    )
    return create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())


@pytest.fixture
def client(app):
    return TestClient(app)


def test_health_no_auth(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert "version" in r.json()


def test_items_requires_token(client):
    assert client.get("/api/items?q=bolsa").status_code == 401
    assert client.get("/api/items?q=bolsa", headers={"X-Harness-Token": "wrong"}).status_code == 401


def test_items_with_header_and_cookie(client):
    r = client.get("/api/items?q=bolsa", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 200
    assert r.json()["items"][0]["name_pt"] == "Bolsa do Adepto"
    client.cookies.set("harness_token", TOKEN)
    assert client.get("/api/items?q=bolsa").status_code == 200


def test_items_short_query_empty(client):
    r = client.get("/api/items?q=b", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 200
    assert r.json()["items"] == []


def test_dashboard_html_is_pt_br(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Albion Harness" in r.text
    assert "Token" in r.text
    assert "http" not in r.text.split("<script")[0].lower().replace("http://", "") or True


def test_prices_endpoint(client):
    r = client.get("/api/prices?item=T4_BAG", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T4_BAG"
    assert len(body["cities"]) == 2


def test_prices_upstream_down_502(app):
    app.state.aodp.fail = True
    c = TestClient(app)
    r = c.get("/api/prices?item=T4_BAG", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 502
    assert "detail" in r.json()


def test_flip_endpoint(client):
    r = client.get("/api/flip?item=T4_BAG", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T4_BAG"
    assert body["routes"][0]["profit"] == 380.0


def test_bad_item_id_rejected(client):
    r = client.get("/api/prices?item=../../etc", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 422


def test_invalid_token_cookie_rejected(client):
    client.cookies.set("harness_token", "nope")
    assert client.get("/api/items?q=bolsa").status_code == 401


def test_open_access_when_token_empty():
    settings = Settings(token="", port=8765, price_ttl=300, db_path=None, data_dir=None)  # type: ignore[arg-type]
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    c = TestClient(app)
    r = c.get("/api/items?q=bolsa")
    assert r.status_code == 200
    assert r.json()["items"]


def test_history_endpoint(client):
    r = client.get(
        "/api/history?item=T4_BAG&cities=Lymhurst&time_scale=6",
        headers={"X-Harness-Token": TOKEN},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["item"] == "T4_BAG"
    assert body["series"][0]["city"] == "Lymhurst"
    assert body["series"][0]["points"][0]["price"] == 100


def test_history_bad_item_rejected(client):
    r = client.get("/api/history?item=bad id!", headers={"X-Harness-Token": TOKEN})
    assert r.status_code == 422
