from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return []

    def browse(self, category=None, tier=None, enchant=None, q=None, limit=500):
        items = [
            {
                "unique_name": "T4_BAG",
                "name_pt": "Bolsa do Adepto",
                "tier": 4,
                "enchantment": 0,
                "category": "bags",
            }
        ]
        if category and category != "bags":
            items = []
        return {"items": items[:limit], "total": 1, "counts": {"all": 1, "bags": 1}}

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
                {"city": "Bridgewatch", "sell_price_min": 0, "buy_price_max": 0, "has_data": False},
            ],
        }


def make_client(tmp_path):
    settings = Settings(
        token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    return TestClient(app)


def test_market_top(tmp_path):
    c = make_client(tmp_path)
    r = c.get("/api/market/top", params={"item": "T4_BAG"})
    assert r.status_code == 200
    b = r.json()
    assert b["best_sells"][0]["city"] == "Lymhurst"
    assert b["best_buys"][0]["city"] == "Caerleon"


def test_calc_upgrade(tmp_path):
    c = make_client(tmp_path)
    r = c.post(
        "/api/calc",
        json={"kind": "upgrade", "args": {"base_price": 1000, "target_price": 1500, "tax": 0.08}},
    )
    assert r.status_code == 200
    out = r.json()["result"]
    assert out["profit"] == 380.0


def test_calc_item_power(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/calc", json={"kind": "item_power", "args": {"tier": 8, "enchant": 4}})
    assert r.status_code == 200
    assert r.json()["result"]["item_power"] == 1500


def test_calc_invalid(tmp_path):
    c = make_client(tmp_path)
    r = c.post("/api/calc", json={"kind": "nope", "args": {}})
    assert r.status_code == 422


def test_export_prices_csv(tmp_path):
    c = make_client(tmp_path)
    r = c.get("/api/export/prices", params={"item": "T4_BAG"})
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "city,quality" in r.text
    assert "Lymhurst" in r.text


def test_features_and_tools(tmp_path):
    c = make_client(tmp_path)
    r = c.get("/api/features")
    assert r.status_code == 200
    assert "afm_routes_seen" in r.json()
    r = c.get("/tools")
    assert r.status_code == 200
    body = r.text
    assert '<div id="root">' in body
    assert "JSON.stringify" not in body


def test_index_serves_spa_without_json_dump(tmp_path):
    c = make_client(tmp_path)
    r = c.get("/")
    assert r.status_code == 200
    html = r.text
    assert r.headers["content-type"].startswith("text/html")
    assert '<div id="root">' in html
    assert "JSON.stringify" not in html


def test_calc_flip_get_compat(tmp_path):
    c = make_client(tmp_path)
    r = c.get(
        "/api/calc",
        params={"kind": "flip", "buy": 10000, "sell": 12000, "tax": 6.5, "setup": 2.5},
    )
    assert r.status_code == 200
    b = r.json()
    result = b.get("result") or b
    assert "profit" in result

def test_frontend_source_has_no_json_stringify():
    from pathlib import Path
    src = Path('webapp/src')
    if not src.exists():
        return
    bad = []
    for p in src.rglob('*'):
        if p.is_file() and p.suffix in {'.js', '.jsx', '.ts', '.tsx'}:
            txt = p.read_text(encoding='utf-8', errors='ignore')
            if 'JSON.stringify' in txt:
                bad.append(str(p))
    assert not bad, bad



def test_builds_specs_portfolio_lootlog(tmp_path):
    c = make_client(tmp_path)
    assert c.post("/api/builds", json={"name": "ZvZ", "weapon": "T8"}) .status_code == 200
    assert c.get("/api/builds").json()["items"][0]["name"] == "ZvZ"
    assert c.post("/api/specs", json={"name": "Claymore", "mastery": 100}).status_code == 200
    payload = {"item": "T4_BAG", "city": "Lymhurst", "qty": 1, "buy_price": 1000}
    assert c.post("/api/portfolio", json=payload).status_code == 200
    loot = {"item": "T4_BAG", "qty": 1, "silver": 500}
    assert c.post("/api/lootlog", json=loot).status_code == 200
    assert len(c.get("/api/lootlog").json()["items"]) == 1


def test_catalog_browse(tmp_path):
    c = make_client(tmp_path)
    r = c.get("/api/catalog", params={"category": "bags", "enchant": 0})
    assert r.status_code == 200
    b = r.json()
    assert b["items"][0]["unique_name"] == "T4_BAG"
    assert b["counts"]["bags"] == 1
    r = c.get("/api/catalog", params={"category": "weapons"})
    assert r.json()["items"] == []
