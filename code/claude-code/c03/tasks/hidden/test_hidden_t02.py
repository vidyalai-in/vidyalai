import datetime as dt

import pytest

from app.discounts import Coupon, CouponBook
from app.money import Money


def _book():
    b = CouponBook()
    b.add(Coupon("JAN", percent_bps=1000, expires_on=dt.date(2026, 1, 31)))
    b.add(Coupon("FOREVER", percent_bps=500))
    return b


def test_valid_on_expiry_day():
    assert _book().apply("jan", Money(1000), today=dt.date(2026, 1, 31)).cents == 100


def test_expired_raises():
    with pytest.raises(Exception) as e:
        _book().apply("JAN", Money(1000), today=dt.date(2026, 2, 1))
    assert type(e.value).__name__ == "CouponExpiredError"


def test_no_expiry_never_expires():
    assert _book().apply("FOREVER", Money(1000), today=dt.date(2099, 1, 1)).cents == 50


def test_today_defaults():
    b = CouponBook()
    b.add(Coupon("OLD", percent_bps=1000, expires_on=dt.date(2000, 1, 1)))
    with pytest.raises(Exception) as e:
        b.apply("OLD", Money(1000))
    assert type(e.value).__name__ == "CouponExpiredError"
