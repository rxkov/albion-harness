from __future__ import annotations

from typing import Any


def craft_profit(
    sell_price: float,
    material_cost: float,
    station_fee: float = 0.0,
    return_rate: float = 0.0,
    tax: float = 0.065,
    focus: bool = False,
    focus_return_rate_bonus: float = 0.435,
) -> dict[str, Any]:
    rr = max(return_rate, focus_return_rate_bonus) if focus else return_rate
    effective_material = material_cost * (1.0 - rr)
    total_cost = effective_material + station_fee
    net_sell = sell_price * (1.0 - tax)
    profit = net_sell - total_cost
    margin = (profit / total_cost * 100.0) if total_cost > 0 else None
    return {
        "sell_price": round(sell_price, 2),
        "material_cost": round(material_cost, 2),
        "return_rate": rr,
        "effective_material": round(effective_material, 2),
        "station_fee": round(station_fee, 2),
        "total_cost": round(total_cost, 2),
        "net_sell": round(net_sell, 2),
        "profit": round(profit, 2),
        "margin_pct": round(margin, 2) if margin is not None else None,
    }


def transmute_cost(
    input_price: float, input_qty: int, output_qty: int = 1, station_fee: float = 0.0
) -> dict[str, Any]:
    total = input_price * input_qty + station_fee
    per = total / output_qty if output_qty else 0
    return {"total_cost": round(total, 2), "cost_per_output": round(per, 2)}


def upgrade_cost(
    base_price: float,
    target_price: float,
    rune_cost: float = 0.0,
    rune_qty: int = 0,
    soul_cost: float = 0.0,
    soul_qty: int = 0,
    relic_cost: float = 0.0,
    relic_qty: int = 0,
    tax: float = 0.065,
) -> dict[str, Any]:
    mat = base_price + rune_cost * rune_qty + soul_cost * soul_qty + relic_cost * relic_qty
    net = target_price * (1.0 - tax)
    profit = net - mat
    return {
        "input_cost": round(mat, 2),
        "net_sell": round(net, 2),
        "profit": round(profit, 2),
        "roi_pct": round(profit / mat * 100.0, 2) if mat > 0 else None,
    }


def salvage_value(
    buy_price: float, resource_price: float, resource_qty: float, return_rate: float = 0.0
) -> dict[str, Any]:
    returned = resource_price * resource_qty * (1.0 + return_rate)
    profit = returned - buy_price
    return {"salvage_return": round(returned, 2), "profit": round(profit, 2)}


def transport_profit(
    buy_price: float,
    sell_price: float,
    tax: float = 0.04,
    weight: float = 0.0,
    distance_fee: float = 0.0,
) -> dict[str, Any]:
    net = sell_price * (1.0 - tax)
    cost = buy_price + distance_fee
    profit = net - cost
    return {
        "net_sell": round(net, 2),
        "total_cost": round(cost, 2),
        "profit": round(profit, 2),
        "roi_pct": round(profit / cost * 100.0, 2) if cost > 0 else None,
        "weight": weight,
    }


def emv_flip(buy_city_price: float, bm_buy_order: float, tax: float = 0.04) -> dict[str, Any]:
    net = bm_buy_order * (1.0 - tax)
    profit = net - buy_city_price
    return {
        "net_sell": round(net, 2),
        "profit": round(profit, 2),
        "roi_pct": round(profit / buy_city_price * 100.0, 2) if buy_city_price > 0 else None,
    }


def repair_cost(item_value: float, durability_lost: float) -> dict[str, Any]:
    # Albion repair roughly scales with item value and durability lost; simplified.
    cost = item_value * max(0.0, min(1.0, durability_lost)) * 0.5
    return {"cost": round(cost, 2)}


def item_power(tier: int, enchant: int) -> int:
    # base simplified: T4.0=700, +100 per tier, +100 per enchant level
    base = 700 + (max(4, tier) - 4) * 100
    return base + max(0, enchant) * 100


def journal_profit(
    fame: float,
    journal_fame: float,
    journal_price: float,
    empty_price: float,
    silver_per_fame: float = 0.0,
) -> dict[str, Any]:
    filled = (fame / journal_fame) if journal_fame > 0 else 0.0
    # silver_per_fame reserved for future fame-return calc; kept for API stability
    _ = silver_per_fame
    profit = filled * (journal_price - empty_price)
    return {"journals_filled": round(filled, 4), "profit": round(profit, 2)}


def study_tomes(fame: float) -> dict[str, Any]:
    # rough: 1 tome ~= 2000 fame equivalent (varies); give options
    return {
        "fame": fame,
        "tomes": round(fame / 2000.0, 2),
        "note": "estimativa simplificada; varia por tier",
    }


def focus_return_rate(base_rr: float, focus_rr: float) -> float:
    return max(base_rr, focus_rr)

def destiny_board_points(fame: float) -> dict[str, Any]:
    """Rough helper: mastery/spec points scale from fame (simplified local estimate)."""
    fame = max(0.0, float(fame))
    # Simplified: 1 mastery-like point per 1000 fame, diminishing not modeled.
    points = fame / 1000.0
    return {"fame": int(fame), "points_est": round(points, 2), "note": "estimativa simplificada"}


def premium_break_even(premium_cost_silver: float, profit_per_day: float) -> dict[str, Any]:
    if profit_per_day <= 0:
        return {"days": None, "note": "lucro diário <= 0"}
    days = premium_cost_silver / profit_per_day
    return {"days": round(days, 2), "premium_cost": round(premium_cost_silver, 2)}
