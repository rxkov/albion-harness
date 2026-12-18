from __future__ import annotations

from typing import Any

BLACK_MARKET = "Black Market"


def routes(
    prices: list[dict[str, Any]],
    tax: float = 0.08,
    extra_cost: float = 0.0,
) -> list[dict[str, Any]]:
    """Compute profitable buy-city -> sell-city routes from price rows.

    Buy from the lowest sell order (`sell_price_min`). Sell into sell orders
    (`sell_price_min`), except Black Market where you sell to buy orders
    (`buy_price_max`).
    """
    buys: list[tuple[str, int]] = []
    sells: list[tuple[str, int]] = []
    for row in prices:
        city = row["city"]
        sell_min = int(row.get("sell_price_min") or 0)
        buy_max = int(row.get("buy_price_max") or 0)
        if sell_min > 0:
            buys.append((city, sell_min))
        destination = buy_max if city == BLACK_MARKET else sell_min
        if destination > 0 and city not in {c for c, _ in sells}:
            sells.append((city, destination))

    out: list[dict[str, Any]] = []
    for buy_city, buy_price in buys:
        for sell_city, sell_price in sells:
            if buy_city == sell_city:
                continue
            net_sell = round(sell_price * (1.0 - tax), 2)
            profit = round(net_sell - buy_price - extra_cost, 2)
            if profit <= 0:
                continue
            roi_pct = round(profit / buy_price * 100.0, 2) if buy_price > 0 else None
            out.append(
                {
                    "buy_city": buy_city,
                    "sell_city": sell_city,
                    "buy_price": buy_price,
                    "sell_price": sell_price,
                    "net_sell": net_sell,
                    "profit": profit,
                    "roi_pct": roi_pct,
                    "tax": tax,
                    "extra_cost": extra_cost,
                }
            )
    out.sort(key=lambda r: (r["profit"], r["roi_pct"] or 0.0), reverse=True)
    return out
