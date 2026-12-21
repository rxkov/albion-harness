from __future__ import annotations

import json
import threading

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.api.store import (
    load_json_list,
    quarantine_count,
    save_json_list,
)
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

    def fetch_prices(self, item_id, cities=None, quality=1):
        return {
            "item": item_id,
            "stale": False,
            "fetched_at": 1000.0,
            "cities": [
                {"city": "Lymhurst", "sell_price_min": 900, "buy_price_max": 800, "has_data": True},
            ],
        }


def make_client(tmp_path):
    settings = Settings(
        token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    return TestClient(app)


def test_watchlist_invalid_payload_returns_422(tmp_path):
    c = make_client(tmp_path)
    # invalid item
    r = c.post(
        "/api/watchlist",
        json={"item": "???", "city": "Lymhurst", "kind": "sell_below", "threshold": 100},
    )
    assert r.status_code == 422
    assert "detail" in r.json()
    # invalid kind
    r = c.post(
        "/api/watchlist",
        json={"item": "T4_BAG", "city": "Lymhurst", "kind": "nope", "threshold": 100},
    )
    assert r.status_code == 422
    assert "kind" in r.json()["detail"]
    # invalid threshold type
    r = c.post(
        "/api/watchlist",
        json={"item": "T4_BAG", "city": "Lymhurst", "kind": "sell_below", "threshold": "abc"},
    )
    assert r.status_code == 422


def test_builds_invalid_payload_returns_422(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/builds", json={"name": ""})
    assert r.status_code == 422
    r = c.post("/api/builds", json={"name": "ok", "role": 123})
    assert r.status_code == 422
    assert "role" in r.json()["detail"]


def test_portfolio_invalid_payload_returns_422(tmp_path):
    c = make_client(tmp_path)
    r = c.post(
        "/api/portfolio", json={"item": "BAD ITEM!", "city": "Lymhurst", "qty": 1, "buy_price": 1}
    )
    assert r.status_code == 422
    r = c.post(
        "/api/portfolio", json={"item": "T4_BAG", "city": "Lymhurst", "qty": -1, "buy_price": 1}
    )
    assert r.status_code == 422
    assert "qty" in r.json()["detail"]


def test_corrupted_json_does_not_crash_and_is_quarantined(tmp_path):
    c = make_client(tmp_path)
    # corrupt builds file
    (tmp_path / "builds.json").write_text("{broken", encoding="utf-8")
    r = c.get("/api/builds")
    assert r.status_code == 200
    assert r.json()["items"] == []
    # quarantined backup exists
    backups = list(tmp_path.glob("builds.corrupt-*.json"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == "{broken"
    # endpoint still works after recovery
    r = c.post("/api/builds", json={"name": "AfterCorrupt"})
    assert r.status_code == 200
    assert len(r.json()["items"]) == 1


def test_atomic_write_leaves_valid_json(tmp_path):
    c = make_client(tmp_path)
    # write many entries; file should always be valid JSON
    for i in range(30):
        r = c.post("/api/specs", json={"name": f"S{i}", "mastery": i, "spec": i})
        assert r.status_code == 200
    p = tmp_path / "specs.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    assert isinstance(data, list)
    assert len(data) == 30
    # no temp files left behind
    leftovers = list(tmp_path.glob(".specs.json.tmp-*"))
    assert leftovers == []


def test_concurrent_writes_do_not_corrupt(tmp_path):
    c = make_client(tmp_path)
    errors: list[Exception] = []

    def worker(n: int) -> None:
        try:
            for i in range(10):
                r = c.post(
                    "/api/builds",
                    json={
                        "name": f"B{n}-{i}",
                        "role": "r",
                        "weapon": "w",
                        "armor": "a",
                        "notes": "",
                    },
                )
                assert r.status_code == 200
        except Exception as e:  # noqa: BLE001
            errors.append(e)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    data = json.loads((tmp_path / "builds.json").read_text(encoding="utf-8"))
    assert isinstance(data, list)
    # all entries are valid dicts with required name
    assert all(isinstance(x, dict) and "name" in x for x in data)
    # no temp files left behind
    assert list(tmp_path.glob(".builds.json.tmp-*")) == []


def test_list_limit_enforced(tmp_path):
    c = make_client(tmp_path)
    # create 501 builds (limit 500)
    # Directly write 500 then add one more via API to confirm cap behavior.

    save_json_list(
        tmp_path,
        "builds",
        [
            {"id": str(i), "name": f"B{i}", "role": "", "weapon": "", "armor": "", "notes": ""}
            for i in range(500)
        ],
    )
    r = c.post("/api/builds", json={"name": "Overflow"})
    assert r.status_code == 200
    # capped at 500
    assert len(r.json()["items"]) == 500


def test_quarantine_count_increments(tmp_path):
    before = quarantine_count()
    p = tmp_path / "bad.json"
    p.write_text("{broken", encoding="utf-8")
    assert load_json_list(tmp_path, "bad") == []
    assert quarantine_count() == before + 1
