import pytest

from app.catalog import Catalog, Product
from app.errors import ValidationError
from app.money import Money


def test_catalog_search_by_tag(catalog):
    assert [p.sku for p in catalog.search("office")] == ["NB-A5", "PEN-01"]


def test_catalog_rejects_duplicate(catalog):
    with pytest.raises(ValidationError):
        catalog.add(Product("PEN-01", "Red pen", Money(150)))


def test_catalog_rejects_lowercase_sku():
    with pytest.raises(ValidationError):
        Product("pen-01", "Pen", Money(150))
