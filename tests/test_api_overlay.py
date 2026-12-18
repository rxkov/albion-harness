from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.cache import Cache
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return []

    def get(self, name):
        return {"unique_name": name, "name_pt": name, "tier": 4}


class FakeAodp:
    def __init__(self):
        self.cache = Cache(":memory:")

    def fetch_prices(self, item_id, cities=None, quality=1):
        rows = [
            {"city": "Lymhurst", "sell_price_min": 900, "buy_price_max": 800, "has_data": True},
            {"city": "Caerleon", "sell_price_min": 1200, "buy_price_max": 1000, "has_data": True},
            {"city": "Black Market", "sell_price_min": 0, "buy_price_max": 1500, "has_data": True},
        ]
        if cities:
            rows = [r for r in rows if r["city"] in cities]
        return {"item": item_id, "stale": False, "fetched_at": 1000.0, "cities": rows}


OCR_REPLY = (
    '{"player":"Juan","map":"Fort Sterling","open_ui":"bank",'
    '"city":"Fort Sterling","item_query":"madeira t4","item_id":"T4_WOOD",'
    '"action":"sell","translation":"vamos la","advice":"venda em Lymhurst",'
    '"chat":[{"nick":"Juan","msg":"vamos"}]}'
)


def make_app(tmp_path):
    settings = Settings(
        token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    app.state.chat_fn = lambda prompt, model, thread="ocr": OCR_REPLY
    return app


def test_overlay_state_roundtrip(tmp_path):
    app = make_app(tmp_path)
    client = TestClient(app)
    idle = client.get("/api/overlay/state").json()
    assert idle["ok"] is True
    assert idle["status"] == "idle"
    payload = {
        "status": "live",
        "city": "Fort Sterling",
        "lines": [{"text": "Bank of Fort Sterling", "x": 1, "y": 2, "w": 3, "h": 4}],
    }
    assert client.post("/api/overlay/state", json=payload).status_code == 200
    got = client.get("/api/overlay/state").json()
    assert got["status"] == "live"
    assert got["city"] == "Fort Sterling"
    assert got["age"] >= 0


def test_ocr_analyze_with_lines_returns_chat_annotation(tmp_path):
    app = make_app(tmp_path)
    client = TestClient(app)
    body = {
        "image": {"w": 1024, "h": 768},
        "lines": [
            {"text": "[12:30] Juan: hola amigo", "x": 20, "y": 560, "w": 200, "h": 14},
            {"text": "[12:31] Juan: vamos", "x": 20, "y": 580, "w": 160, "h": 14},
        ],
    }
    r = client.post("/api/ocr-analyze", json=body)
    assert r.status_code == 200
    data = r.json()
    assert data["meta"]["player"] == "Juan"
    assert data["meta"]["item_id"] == "T4_WOOD"
    assert data["translation"] == "vamos la"
    assert data["anns"]
    assert data["anns"][0]["kind"] == "chat"
    assert data["anns"][0]["rect"]["y"] > 500


def test_ocr_analyze_empty_422(tmp_path):
    client = TestClient(make_app(tmp_path))
    assert client.post("/api/ocr-analyze", json={"lines": []}).status_code == 422


def test_overlay_hud_returns_market(tmp_path):
    client = TestClient(make_app(tmp_path))
    r = client.post(
        "/api/overlay/hud",
        json={"city": "Lymhurst", "item": "T4_WOOD", "player": "Juan"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["best_sell"]["city"] == "Lymhurst"
    assert data["best_buy"]["city"] == "Black Market"
    assert data["flips"]
    assert data["advice"]


def test_overlay_pages(tmp_path):
    client = TestClient(make_app(tmp_path))
    live = client.get("/live")
    assert live.status_code == 200
    assert '<div id="root">' in live.text
    ov = client.get("/overlay")
    assert ov.status_code == 200
    assert "text/html" in ov.headers["content-type"]
