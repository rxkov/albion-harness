from albion_harness.calculators import (
    craft_profit,
    destiny_board_points,
    emv_flip,
    focus_return_rate,
    item_power,
    journal_profit,
    premium_break_even,
    repair_cost,
    salvage_value,
    study_tomes,
    transmute_cost,
    transport_profit,
    upgrade_cost,
)


def test_craft_profit_basic():
    out = craft_profit(sell_price=10000, material_cost=6000, station_fee=500, return_rate=0.152)
    assert out["profit"] > 0
    assert out["total_cost"] < 10000


def test_transmute_cost():
    out = transmute_cost(input_price=1000, input_qty=2, output_qty=1, station_fee=200)
    assert out["cost_per_output"] == 2200


def test_upgrade_cost():
    out = upgrade_cost(base_price=5000, target_price=12000, rune_cost=1000, rune_qty=2, tax=0.065)
    assert out["profit"] == round(12000 * 0.935 - (5000 + 2000), 2)


def test_salvage_value():
    out = salvage_value(buy_price=10000, resource_price=100, resource_qty=32, return_rate=0.0)
    assert out["salvage_return"] == 3200
    assert out["profit"] == -6800


def test_transport_profit():
    out = transport_profit(buy_price=1000, sell_price=1500, tax=0.04, weight=2.0, distance_fee=0)
    assert out["profit"] == round(1500 * 0.96 - 1000, 2)


def test_emv_flip():
    out = emv_flip(buy_city_price=1000, bm_buy_order=1600, tax=0.04)
    assert out["profit"] == round(1600 * 0.96 - 1000, 2)


def test_repair_cost():
    out = repair_cost(item_value=100000, durability_lost=0.2)
    assert out["cost"] == 10000.0


def test_item_power():
    assert item_power(4, 0) == 700
    assert item_power(8, 0) == 1100
    assert item_power(8, 4) == 1500


def test_journal_profit():
    out = journal_profit(
        fame=1200, journal_fame=1200, journal_price=2000, empty_price=500, silver_per_fame=0
    )
    assert out["journals_filled"] == 1.0
    assert out["profit"] == 1500.0


def test_study_tomes():
    out = study_tomes(fame=10000)
    assert out["tomes"] > 0


def test_rrr_focus():
    assert focus_return_rate(0.152, 0.435) >= 0.435


def test_destiny_board_points():
    out = destiny_board_points(10000)
    assert out["points_est"] == 10.0


def test_premium_break_even():
    out = premium_break_even(20_000_000, 500_000)
    assert out["days"] == 40.0


def test_premium_break_even_zero():
    out = premium_break_even(1000, 0)
    assert out["days"] is None
