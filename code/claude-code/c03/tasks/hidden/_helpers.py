from decimal import Decimal


def as_cents(x):
    """Accept Money, int cents, float/Decimal dollars."""
    if hasattr(x, "cents"):
        return x.cents
    if isinstance(x, bool):
        raise TypeError(x)
    if isinstance(x, int):
        return x
    if isinstance(x, (float, Decimal)):
        return int(round(Decimal(str(x)) * 100))
    raise TypeError(f"not an amount: {x!r}")


def make_catalog():
    from app.catalog import Catalog, Product
    from app.money import Money
    c = Catalog("USD")
    c.add(Product("PEN-01", "Blue pen", Money(150), "standard", ["office", "pen"]))
    c.add(Product("NB-A5", "A5 notebook", Money(899), "standard", ["office", "paper"]))
    c.add(Product("BK-PY", "Python Basics (book)", Money(2450), "books", ["book"]))
    c.add(Product("TEA-GR", "Green tea, 50 bags", Money(625), "reduced", ["food", "tea"]))
    return c
