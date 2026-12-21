from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return []

    def get(self, name):
        return None


class FakeAodp:
    def __init__(self):
        from albion_harness.cache import Cache

        self.cache = Cache(":memory:")


def make_client(tmp_path):
    settings = Settings(
        token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    return TestClient(app)


def test_overlay_state_v1_valid_payload(tmp_path):
    c = make_client(tmp_path)
    payload = {
        "version": 1,
        "status": "live",
        "city": "Lymhurst",
        "item": "t4_bag",
        "player": "Rx",
        "ui": "market",
        "lines": [{"text": "hello"}],
        "anns": [],
        "meta": {"map": "Lymhurst"},
    }
    r = c.post("/api/overlay/state", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["state"]["version"] == 1
    assert body["state"]["item"] == "T4_BAG"
    assert body["state"]["ui"] == "market"
    got = c.get("/api/overlay/state").json()
    assert got["status"] == "live"
    assert got["player"] == "Rx"
    assert got["version"] == 1


def test_overlay_state_v1_partial_payload_tolerated(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/overlay/state", json={"status": "idle"})
    assert r.status_code == 200
    got = c.get("/api/overlay/state").json()
    assert got["ok"] is True
    assert got["status"] == "idle"
    assert got["city"] == ""
    assert got["lines"] == []
    assert got["meta"] == {}


def test_overlay_state_invalid_payload_returns_422(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/overlay/state", json=["nope"])
    assert r.status_code == 422
    assert "detail" in r.json()
    r = c.post("/api/overlay/state", json={"lines": "nope"})
    assert r.status_code == 422
