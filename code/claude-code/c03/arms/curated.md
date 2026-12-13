# shopbill

Catalog, cart, inventory, coupons, tax and invoices. Standard library only.

## Commands
- Run all tests: `python -m pytest -q`
- Run one file: `python -m pytest -q tests/test_cart.py`

## House conventions (apply to every change)
- Money: amounts are `app.money.Money` (integer cents). Never use float for money or
  rates. Percentages are integer basis points (1% = 100 bps): use `Money.percent_bps()`.
- Logging: `from app.log import get_logger` then `log = get_logger(__name__)`.
  Never `print()`, never `logging.getLogger()` directly.
- Errors: raise only exceptions defined in `app/errors.py`. A new error type goes in
  `app/errors.py` and subclasses `AppError` (or one of its subclasses), never `Exception`
  or `ValueError`.
- Docstrings: every public function and method gets a Google-style docstring with
  `Args:`, `Returns:` and `Raises:` sections where they apply.
- Changelog: every behavior change adds a line under `## Unreleased` in `CHANGES.md`.
- Tests: every change comes with tests in `tests/test_<module>.py`, named
  `test_<module>_<behavior>`, e.g. `test_cart_merge_adds_quantities`.

## Gotchas
- `app/legacy/` is still live (nightly export) but its floats, `print()` calls and
  reST docstrings are old patterns: don't copy them into new code, including new code
  in `app/legacy/` itself.
- Some older modules (`storage.py`, `discounts.py`) predate these rules; when you touch
  them, new code follows the rules above.
