from __future__ import annotations

import httpx

from albion_harness.cache import Cache
from albion_harness.items import Catalog

BAG_JSON = {
    "uniqueName": "T4_BAG",
    "localizedNames": {"PT-BR": "Bolsa do Adepto", "EN-US": "Adept's Bag"},
    "tier": 4,
    "enchantmentLevel": 0,
    "categoryId": "bags",
    "enchantments": {"enchantments": [{"enchantmentLevel": 1}, {"enchantmentLevel": 2}]},
}


def make_catalog(tmp_path, handler=None, calls=None):
    def default_handler(request: httpx.Request) -> httpx.Response:
        if calls is not None:
            calls.append(str(request.url))
        if request.url.path.endswith("/items/T4_BAG/data"):
            return httpx.Response(200, json=BAG_JSON)
        return httpx.Response(404, json={"code": 404})

    client = httpx.Client(transport=httpx.MockTransport(handler or default_handler))
    cache = Cache(tmp_path / "t.db")
    return Catalog(cache, client, base_url="https://gameinfo.example")


def test_refresh_item_creates_base_and_enchant_variants(tmp_path):
    cat = make_catalog(tmp_path)
    items = cat.refresh_item("T4_BAG")
    names = sorted(i["unique_name"] for i in items)
    assert names == ["T4_BAG", "T4_BAG@1", "T4_BAG@2"]
    base = next(i for i in items if i["unique_name"] == "T4_BAG")
    assert base["name_pt"] == "Bolsa do Adepto"
    assert base["tier"] == 4
    assert base["enchantment"] == 0


def test_search_by_pt_br_name_and_by_id(tmp_path):
    cat = make_catalog(tmp_path)
    cat.refresh_item("T4_BAG")
    by_name = cat.search("bolsa")
    assert [i["unique_name"] for i in by_name][:1] == ["T4_BAG"]
    by_id = cat.search("T4_BAG")
    assert by_id
    assert cat.search("x") == []
    assert cat.search("") == []


def test_ensure_fetches_unknown_once(tmp_path):
    calls: list[str] = []
    cat = make_catalog(tmp_path, calls=calls)
    assert cat.get("T7_BOW") is None
    assert cat.ensure("T7_BOW") is None
    assert cat.get("T4_BAG") is None
    assert cat.ensure("T4_BAG") is not None
    n = len(calls)
    assert cat.ensure("T4_BAG") is not None
    assert len(calls) == n


def test_gameinfo_failure_is_graceful(tmp_path):
    def handler(request):
        raise httpx.ConnectError("down", request=request)

    cat = make_catalog(tmp_path, handler=handler)
    assert cat.refresh_item("T4_BAG") == []
    assert cat.search("bolsa") == []


def seed(cat, rows):
    import sqlite3

    with sqlite3.connect(cat.path) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS items (unique_name TEXT PRIMARY KEY, "
            "base_name TEXT NOT NULL, name_pt TEXT, name_en TEXT, tier INTEGER, "
            "enchantment INTEGER, category TEXT, fetched_at REAL)"
        )
        conn.executemany(
            "INSERT OR REPLACE INTO items VALUES (?,?,?,?,?,?,?,?)",
            [(u, b, pt, en, t, e, c, 0.0) for (u, b, pt, en, t, e, c) in rows],
        )


def test_search_aliases_wood_and_accent_insensitive(tmp_path):
    cat = make_catalog(tmp_path)
    seed(
        cat,
        [
            ("T4_WOOD", "T4_WOOD", "Troncos de Pinho", "Pine Logs", 4, 0, "resources"),
            ("T5_WOOD", "T5_WOOD", "Troncos de Cedro", "Cedar Logs", 5, 0, "resources"),
            (
                "T4_POTION_HEAL",
                "T4_POTION_HEAL",
                "Poção de Cura",
                "Healing Potion",
                4,
                0,
                "consumables",
            ),
            ("T4_BAG", "T4_BAG", "Bolsa do Adepto", "Adept's Bag", 4, 0, "bags"),
        ],
    )
    names = [it["unique_name"] for it in cat.search("madeira")]
    assert names == ["T4_WOOD", "T5_WOOD"]
    assert [it["unique_name"] for it in cat.search("wood")] == ["T4_WOOD", "T5_WOOD"]
    assert [it["unique_name"] for it in cat.search("tronco")] == ["T4_WOOD", "T5_WOOD"]
    assert [it["unique_name"] for it in cat.search("pocao")] == ["T4_POTION_HEAL"]


def test_search_natural_query_with_tier_word(tmp_path):
    cat = make_catalog(tmp_path)
    rows = [
        ("T2_BAG", "T2_BAG", "Bolsa do Novato", "Novice's Bag", 2, 0, "bags"),
        ("T4_BAG", "T4_BAG", "Bolsa do Adepto", "Adept's Bag", 4, 0, "bags"),
        ("T4_BAG@1", "T4_BAG", "Bolsa do Adepto", "Adept's Bag", 4, 1, "bags"),
        ("T4_MAIN_SWORD", "T4_MAIN_SWORD", "Espada Larga do Adepto", "Broadsword", 4, 0, "sword"),
        ("T2_WOOD", "T2_WOOD", "Troncos de Bétula", "Birch Logs", 2, 0, "resources"),
    ]
    seed(cat, rows)
    assert [i["unique_name"] for i in cat.search("bolsa 2")] == ["T2_BAG"]
    assert [i["unique_name"] for i in cat.search("madeira 2")] == ["T2_WOOD"]
    assert [i["unique_name"] for i in cat.search("bolsa T4")] == ["T4_BAG", "T4_BAG@1"]
    assert [i["unique_name"] for i in cat.search("bolsa tier 4")] == ["T4_BAG", "T4_BAG@1"]
    assert [i["unique_name"] for i in cat.search("espada larga adepto")] == ["T4_MAIN_SWORD"]
    assert [i["unique_name"] for i in cat.search("bolsa adepto")] == ["T4_BAG", "T4_BAG@1"]
    assert cat.search("bolsa 7") == []
    assert [i["unique_name"] for i in cat.search("t4_bag")] == ["T4_BAG", "T4_BAG@1"]


def test_search_by_id_still_matches_variants(tmp_path):
    cat = make_catalog(tmp_path)
    seed(
        cat,
        [
            (f"T4_BAG{sfx}", "T4_BAG", "Bolsa do Adepto", "Adept's Bag", 4, i, "bags")
            for i, sfx in enumerate(["", "@1", "@2", "@3", "@4"])
        ],
    )
    assert [it["unique_name"] for it in cat.search("T4_BAG")] == [
        "T4_BAG",
        "T4_BAG@1",
        "T4_BAG@2",
        "T4_BAG@3",
        "T4_BAG@4",
    ]


def test_browse_groups_filters_and_counts(tmp_path):
    cat = make_catalog(tmp_path)
    seed(
        cat,
        [
            ("T4_BAG", "T4_BAG", "Bolsa do Adepto", "Adept's Bag", 4, 0, "bags"),
            ("T4_BAG@1", "T4_BAG", "Bolsa do Adepto", "Adept's Bag", 4, 1, "bags"),
            ("T4_MAIN_SWORD", "T4_MAIN_SWORD", "Espada Larga", "Broadsword", 4, 0, "sword"),
            ("T5_MAIN_SWORD", "T5_MAIN_SWORD", "Espada Larga", "Broadsword", 5, 0, "sword"),
            (
                "T4_ARMOR_PLATE_SET1",
                "T4_ARMOR_PLATE_SET1",
                "Armadura",
                "Armor",
                4,
                0,
                "plate_armor",
            ),
            ("T4_WOOD", "T4_WOOD", "Troncos", "Logs", 4, 0, "resources"),
        ],
    )
    res = cat.browse(category="weapons", tier=4)
    assert [i["unique_name"] for i in res["items"]] == ["T4_MAIN_SWORD"]
    assert res["counts"]["weapons"] == 1
    res = cat.browse(category="bags", enchant=1)
    assert [i["unique_name"] for i in res["items"]] == ["T4_BAG@1"]
    res = cat.browse(enchant=0, q="bolsa")
    assert [i["unique_name"] for i in res["items"]] == ["T4_BAG"]
    res = cat.browse(category="armor")
    assert res["items"][0]["unique_name"] == "T4_ARMOR_PLATE_SET1"
    assert res["counts"]["all"] == 6
