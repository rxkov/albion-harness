from __future__ import annotations

from albion_harness.flip import routes

PRICES = [
    {"city": "Caerleon", "sell_price_min": 1000, "buy_price_max": 0, "has_data": True},
    {"city": "Bridgewatch", "sell_price_min": 1200, "buy_price_max": 900, "has_data": True},
    {"city": "Black Market", "sell_price_min": 0, "buy_price_max": 1500, "has_data": True},
]


def test_default_tax_and_ranking():
    out = routes(PRICES, tax=0.08)
    assert out[0]["buy_city"] == "Caerleon"
    assert out[0]["sell_city"] == "Black Market"
    assert out[0]["buy_price"] == 1000
    assert out[0]["sell_price"] == 1500
    assert out[0]["net_sell"] == 1380.0
    assert out[0]["profit"] == 380.0
    assert out[0]["roi_pct"] == 38.0
    profits = [r["profit"] for r in out]
    assert profits == sorted(profits, reverse=True)
    assert all(r["profit"] > 0 for r in out)


def test_black_market_uses_buy_price_max():
    only_bm = [
        {"city": "Bridgewatch", "sell_price_min": 1000, "buy_price_max": 0, "has_data": True},
        {"city": "Black Market", "sell_price_min": 9999, "buy_price_max": 1500, "has_data": True},
    ]
    out = routes(only_bm, tax=0.04)
    bm = next(r for r in out if r["sell_city"] == "Black Market")
    assert bm["sell_price"] == 1500
    assert bm["net_sell"] == 1440.0
    assert bm["profit"] == 440.0


def test_extra_cost_subtracted():
    out = routes(PRICES, tax=0.0, extra_cost=100)
    best = out[0]
    assert best["profit"] == 400.0


def test_no_same_city_and_no_zero_buy():
    prices = [
        {"city": "Caerleon", "sell_price_min": 0, "buy_price_max": 2000, "has_data": True},
        {"city": "Bridgewatch", "sell_price_min": 1500, "buy_price_max": 0, "has_data": True},
    ]
    out = routes(prices)
    assert out == []
    assert all(r["buy_city"] != r["sell_city"] for r in routes(PRICES))


def test_empty_when_no_data():
    assert routes([]) == []
    assert routes([{"city": "Caerleon", "sell_price_min": 0, "buy_price_max": 0}]) == []
