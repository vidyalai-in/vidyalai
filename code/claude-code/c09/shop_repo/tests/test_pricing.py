from shop.cart import Cart
from shop.pricing import add_tax, apply_coupon, to_cents


def test_to_cents():
    assert to_cents("12.345") == 1235


def test_coupon():
    assert apply_coupon(1000, "welcome10") == 900


def test_unknown_coupon():
    assert apply_coupon(1000, "NOPE") == 1000


def test_tax():
    assert add_tax(1000) == 1083


def test_cart_total():
    c = Cart()
    c.add("A1", 500, 2)
    assert c.count() == 2
    assert c.total("VIP20") == 866
