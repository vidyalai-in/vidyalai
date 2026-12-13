# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

Python 3.11+, standard library only. pytest is the test runner (`testpaths = ["tests"]` in `pyproject.toml`). No linter or formatter is configured.

```
python -m pytest -q                                        # full suite (31 tests)
python -m pytest tests/test_invoice.py -q                  # one file
python -m pytest tests/test_invoice.py::test_invoice_coupon_allocated -q   # one test
```

Run from the repo root: the package is imported as `app.*`.

## Architecture

**Money is the unit of account.** `app/money.py` stores integer cents plus an ISO currency code. Adding or comparing different currencies raises `CurrencyMismatchError`, and `*` only accepts ints. Rounding (`percent_bps`) is half-to-even. Catalog, cart, discounts, tax and invoices all use `Money`; don't introduce floats there. `app/legacy/` is the exception (see below).

**Sale pipeline.** The main flow runs through several modules:

1. `catalog.py`: `Product`s keyed by SKU. Validates SKU format (uppercase alphanumerics and dashes) and tax class.
2. `cart.py`: `Cart.add()` copies the product's name, unit price and tax class into a `LineItem`. The copy is taken when the SKU is first added, so later catalog price changes don't affect an open cart.
3. `discounts.py`: a `Coupon` takes a percentage or a fixed amount off the subtotal, capped at the subtotal, with an optional minimum. `CouponBook` looks up codes case-insensitively.
4. `invoice.py` `build_invoice()`: takes the coupon discount off the cart subtotal, splits it across lines in proportion to line amounts (`_allocate`; leftover cents go to the first lines), then computes tax per line on the net amount. `Invoice.total = subtotal - discount + tax`.
5. `Invoice.render()` produces the fixed-width plain-text invoice.

**Tax** (`tax.py`): `RATES[region][tax_class]` is in basis points. An unknown region or tax class raises `NotFoundError`. Tax is rounded per line, so an invoice total can differ by a cent from tax computed on the whole subtotal.

**Inventory** (`inventory.py`) is separate from carts and invoices; nothing in the package connects them, so callers coordinate the flow. Available = on-hand − reserved. Lifecycle: `reserve()` (checked against available), then `commit()` (ships: reduces reserved and on-hand) or `release()` (returns the hold). Note that `release()` doesn't check how many units are reserved, so it can drive `reserved` negative. `commit()` does check.

**Persistence** (`storage.py`): catalogs as JSON with `price_cents`, stock as a SKU→int map.

**Errors**: `errors.py` defines `AppError` and its subclasses. `CouponError` in `discounts.py` subclasses `Exception` directly, so `except AppError` won't catch it.

**Logging**: `log.get_logger(__name__)` returns a child of the `shopbill` logger. The level comes from `SHOPBILL_LOG_LEVEL` (default `WARNING`).

**Legacy reporting** (`app/legacy/reports.py`): works on plain dicts with float prices and prints its output. It doesn't use `Money` and nothing in the core imports it. It backs the nightly export, so changes there affect that job.

## Conventions

- Behavior changes get an entry under `## Unreleased` in `CHANGES.md`. The version is in `pyproject.toml`.
