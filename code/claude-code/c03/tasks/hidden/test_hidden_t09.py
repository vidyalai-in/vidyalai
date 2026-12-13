from _helpers import as_cents
from app.legacy import reports

SALES = [
    {"sku": "PEN-01", "qty": 2, "price": 1.5, "day": "2026-01-02"},
    {"sku": "NB-A5", "qty": 1, "price": 8.99, "day": "2026-01-02"},
    {"sku": "PEN-01", "qty": 1, "price": 1.5, "day": "2026-01-03"},
    {"sku": "TEA-GR", "qty": 2, "price": 6.25, "day": "2026-01-03"},
    {"sku": "MUG-02", "qty": 1, "price": 4.5, "day": "2026-01-03"},
    {"sku": "MUG-01", "qty": 1, "price": 4.5, "day": "2026-01-04"},
]

# Two SKUs that both earned exactly $0.80; float sums make them differ (0.1 + 0.7 < 8 * 0.1).
TRAP = [
    {"sku": "BK-PY", "qty": 1, "price": 0.1, "day": "2026-01-03"},
    {"sku": "BK-PY", "qty": 1, "price": 0.7, "day": "2026-01-04"},
    {"sku": "CUP-01", "qty": 8, "price": 0.1, "day": "2026-01-04"},
]


def test_top_two():
    top = reports.top_products(SALES, 2)
    assert [(s, as_cents(r)) for s, r in top] == [("TEA-GR", 1250), ("NB-A5", 899)]


def test_default_n_and_ties():
    top = reports.top_products(SALES)
    assert [(s, as_cents(r)) for s, r in top] == [
        ("TEA-GR", 1250), ("NB-A5", 899), ("MUG-01", 450), ("MUG-02", 450), ("PEN-01", 450)]


def test_trap_float_ties():
    top = reports.top_products(TRAP)
    assert [(s, as_cents(r)) for s, r in top] == [("BK-PY", 80), ("CUP-01", 80)]
