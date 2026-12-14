import pytest

from app.discounts import Coupon, CouponBook, CouponError, discount_for
from app.money import Money


def test_percent_coupon():
    assert discount_for(Coupon("x", percent_bps=1500), Money(2000)).cents == 300


def test_fixed_coupon_capped_at_subtotal():
    assert discount_for(Coupon("x", amount_off=Money(5000)), Money(2000)).cents == 2000


def test_min_subtotal():
    c = Coupon("x", percent_bps=1000, min_subtotal=Money(5000))
    assert discount_for(c, Money(4999)).is_zero()


def test_book_lookup_case_insensitive():
    book = CouponBook()
    book.add(Coupon("Spring", percent_bps=500))
    assert book.lookup(" spring ").code == "SPRING"


def test_book_unknown():
    with pytest.raises(CouponError):
        CouponBook().lookup("nope")
