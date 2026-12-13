import pytest

from app.errors import CurrencyMismatchError, ValidationError
from app.money import Money


def test_money_parse_handles_cents():
    assert Money.parse("12.5").cents == 1250
    assert Money.parse("-0.05").cents == -5
    assert Money.parse("1,234.00").cents == 123400


def test_money_parse_rejects_three_decimals():
    with pytest.raises(ValidationError):
        Money.parse("1.005")


def test_money_rejects_float_cents():
    with pytest.raises(ValidationError):
        Money(1.5)


def test_money_add_requires_same_currency():
    with pytest.raises(CurrencyMismatchError):
        Money(100, "USD") + Money(100, "EUR")


def test_money_percent_bps_rounds_half_even():
    assert Money(50).percent_bps(100).cents == 0
    assert Money(150).percent_bps(100).cents == 2
    assert Money(10000).percent_bps(725).cents == 725


def test_money_format():
    assert Money(123456).format() == "$1,234.56"
    assert Money(-305, "EUR").format() == "-€3.05"
