import pytest

from _helpers import make_catalog
from app.cart import Cart


def test_merge_adds_quantities_and_empties_other():
    cat = make_catalog()
    a, b = Cart(cat), Cart(cat)
    a.add("PEN-01", 2)
    b.add("PEN-01", 3)
    b.add("NB-A5", 1)
    a.merge(b)
    assert {l.sku: l.qty for l in a.lines} == {"PEN-01": 5, "NB-A5": 1}
    assert b.is_empty()
    assert a.subtotal().cents == 5 * 150 + 899


def test_merge_currency_mismatch():
    cat = make_catalog()
    a = Cart(cat)
    b = Cart(cat, currency="EUR")
    a.add("PEN-01")
    with pytest.raises(Exception) as e:
        a.merge(b)
    assert type(e.value).__name__ == "CurrencyMismatchError"
