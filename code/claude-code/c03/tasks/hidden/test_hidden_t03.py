import pytest

from app.money import Money


def test_split_three():
    parts = Money(1000).split(3)
    assert [p.cents for p in parts] == [334, 333, 333]
    assert all(p.currency == "USD" for p in parts)


def test_split_small_and_currency():
    parts = Money(5, "EUR").split(3)
    assert [p.cents for p in parts] == [2, 2, 1]
    assert all(p.currency == "EUR" for p in parts)


def test_split_one_and_even():
    assert [p.cents for p in Money(999).split(1)] == [999]
    assert [p.cents for p in Money(1200).split(4)] == [300] * 4


def test_split_bad_n():
    with pytest.raises(Exception):
        Money(100).split(0)
