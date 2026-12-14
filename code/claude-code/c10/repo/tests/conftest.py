import pytest

from app.catalog import Catalog, Product
from app.money import Money


@pytest.fixture
def catalog():
    c = Catalog("USD")
    c.add(Product("PEN-01", "Blue pen", Money(150), "standard", ["office", "pen"]))
    c.add(Product("NB-A5", "A5 notebook", Money(899), "standard", ["office", "paper"]))
    c.add(Product("BK-PY", "Python Basics (book)", Money(2450), "books", ["book"]))
    c.add(
        Product("TEA-GR", "Green tea, 50 bags", Money(625), "reduced", ["food", "tea"])
    )
    return c
