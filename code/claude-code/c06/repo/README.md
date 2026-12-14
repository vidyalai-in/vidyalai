# shopbill

A small Python library for shops: a product catalog, carts, stock reservations, coupons,
sales tax/VAT and plain-text invoices. No dependencies outside the standard library.

```
python -m pytest -q
```

Docs live in `docs/`; `python scripts/check_docs.py` checks them.

Modules live in `app/`; tests in `tests/`. `app/legacy/` holds the old reporting code used by
the nightly export.
