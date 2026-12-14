"""Sales reports (legacy module, still used by the nightly export).

Sales records are dicts: {"sku": str, "qty": int, "price": float, "day": "YYYY-MM-DD"}.
"""

from collections import defaultdict


def daily_totals(sales):
    """Revenue per day.

    :param sales: list of sale dicts
    :returns: dict day -> revenue (float dollars)
    """
    totals = defaultdict(float)
    for s in sales:
        totals[s["day"]] += s["qty"] * s["price"]
    return dict(sorted(totals.items()))


def units_by_sku(sales):
    """Units sold per SKU.

    :param sales: list of sale dicts
    :returns: dict sku -> units
    """
    units = defaultdict(int)
    for s in sales:
        units[s["sku"]] += s["qty"]
    return dict(units)


def average_order_value(sales):
    """Mean revenue per sale record.

    :param sales: list of sale dicts
    :returns: float, 0.0 when there are no sales
    """
    if not sales:
        print("average_order_value: no sales")
        return 0.0
    return round(sum(s["qty"] * s["price"] for s in sales) / len(sales), 2)


def print_summary(sales):
    totals = daily_totals(sales)
    for day, amount in totals.items():
        print(f"{day}  {amount:10.2f}")
    print(f"TOTAL {sum(totals.values()):10.2f}")
