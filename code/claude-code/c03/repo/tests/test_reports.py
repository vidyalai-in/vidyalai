from app.legacy import reports

SALES = [
    {"sku": "PEN-01", "qty": 2, "price": 1.5, "day": "2026-01-02"},
    {"sku": "NB-A5", "qty": 1, "price": 8.99, "day": "2026-01-02"},
    {"sku": "PEN-01", "qty": 1, "price": 1.5, "day": "2026-01-03"},
]


def test_daily_totals():
    t = reports.daily_totals(SALES)
    assert round(t["2026-01-02"], 2) == 11.99


def test_units():
    assert reports.units_by_sku(SALES) == {"PEN-01": 3, "NB-A5": 1}
