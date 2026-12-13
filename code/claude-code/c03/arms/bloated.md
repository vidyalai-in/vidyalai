# shopbill: project handbook for Claude

This file is the team handbook for the shopbill repository. It collects background, process notes,
architecture, history and conventions in one place so new contributors (human or AI) can find them.
Please keep it up to date when you change how something works.

## Table of contents
1. About the project
2. Team and ownership
3. Domain glossary
4. Architecture overview
5. Module reference
6. House conventions
7. Development workflow
8. Release process
9. Deployment and the nightly export
10. On-call and incidents
11. Performance notes
12. Security and privacy
13. History and design decisions
14. FAQ

## 1. About the project

shopbill started in 2025 as the billing core of a small chain of stationery and tea shops. It runs
inside the point-of-sale service, the web shop backend and the nightly export job. The library is
deliberately small and has no third-party dependencies, so it can be vendored into the POS image,
which is built offline. Python 3.11 is the minimum supported version because the POS terminals
run Debian bookworm.

The library covers:
- a product catalog with SKUs, prices, tax classes and tags;
- carts with line items and quantities;
- stock levels with reservations for open carts;
- coupons (percentage or fixed amount, with a minimum subtotal);
- sales tax and VAT for the regions the shops sell into;
- invoices with discount allocation and plain-text rendering;
- JSON storage for catalogs and stock;
- legacy sales reports used by the nightly export.

Out of scope: payments, refunds, shipping, customer accounts and loyalty points. Those live in
other services that call shopbill through its Python API.

## 2. Team and ownership

| Area | Owner | Backup |
|---|---|---|
| Catalog and search | Web shop team | POS team |
| Carts and coupons | Web shop team | Finance engineering |
| Inventory | Warehouse tooling | POS team |
| Tax and invoices | Finance engineering | Web shop team |
| Legacy reports | Data team | Finance engineering |

Code review: one approval from the owning team. Changes to tax rates need a second approval from
finance engineering, who check them against the official rate tables. The data team must be told
about any change to app/legacy/ because the nightly export depends on its output format.

Team rituals:
- Monday planning at 10:00, Thursday demo at 16:00.
- Incident reviews within five working days of any P1 or P2.
- The changelog is read out at the monthly finance sync.

## 3. Domain glossary

- SKU: stock-keeping unit, the product identifier printed on shelf labels. Uppercase letters,
  digits and dashes only.
- On-hand: units physically in the shop or warehouse.
- Reserved: units held for open carts; they are not yet sold.
- Available: on-hand minus reserved.
- Commit: turning a reservation into a sale; units leave on-hand.
- Tax class: how a product is taxed (standard, reduced, books, exempt).
- Region: a tax jurisdiction such as US-CA or EU-DE.
- Basis point (bp): one hundredth of a percent.
- Coupon: a discount code a customer types at checkout.
- Allocation: spreading an invoice-level discount across lines before tax.
- Net: a line amount after its share of the discount, before tax.
- Invoice number: INV- followed by six digits, strictly increasing per shop.
- Nightly export: the job that writes the previous day's sales to the finance data warehouse.
- POS: point of sale, the till software in the shops.
- Web shop: the online store backend.

## 4. Architecture overview

shopbill is a plain Python package, `app`, with one module per concept. There is no framework and
no global state apart from the logging configuration. Objects are created by the calling service
and passed in explicitly. Modules depend on each other in one direction only:

```
money, errors, log      (no internal dependencies apart from errors)
catalog                 (money, errors)
inventory               (errors, log)
tax                     (money, errors)
cart                    (catalog, money, errors)
discounts               (money)
invoice                 (cart, discounts, tax, money, errors, log)
storage                 (catalog, inventory, money)
legacy/reports          (none)
```

Keep it that way: a module must not import a module that appears later in the list. The POS image
imports only money, catalog, cart, tax and invoice, so those must stay importable without the others.

Data flow at checkout:
1. The calling service builds a Catalog (from storage or its own database).
2. A Cart collects line items; the service reserves stock with Inventory.reserve().
3. On payment, the service builds an Invoice with build_invoice(), optionally with a Coupon.
4. The service commits the reservations and stores the rendered invoice.
5. Abandoned carts release their reservations after 30 minutes (handled by the caller).

Threading: none of the classes are thread-safe. The web shop creates one Inventory per worker and
synchronizes through its database; the POS is single-threaded.

## 5. Module reference

Generated from the source in October 2026 and pasted here for quick reference.

### `app/__init__.py`
shopbill: a small catalog, cart, inventory and invoicing library.


### `app/cart.py`
Shopping carts.

- class `LineItem`: One product line in a cart.
  - `amount(self)`: Line total before discounts and tax.
- class `Cart`: A customer's cart: an ordered set of line items in one currency.
  - `add(self, sku, qty)`: Add units of a product, merging with an existing line.
  - `set_qty(self, sku, qty)`: Set a line's quantity; zero removes the line.
  - `remove(self, sku)`: Remove a line if present.
  - `lines(self)`: Line items in the order they were first added.
  - `item_count(self)`: Total units across all lines.
  - `subtotal(self)`: Sum of line amounts before discounts and tax.
  - `is_empty(self)`: 

### `app/catalog.py`
Product catalog.

- class `Product`: A sellable product.
- class `Catalog`: An in-memory set of products keyed by SKU.
  - `add(self, product)`: Add a product.
  - `get(self, sku)`: Look up a product.
  - `remove(self, sku)`: Remove and return a product.
  - `search(self, query)`: Find products whose name or tags contain the query.
  - `by_tax_class(self, tax_class)`: Return the products in one tax class, sorted by SKU.
  - `all(self)`: Return every product, sorted by SKU.

### `app/discounts.py`
Coupons and discounts.

- class `CouponError`: 
- class `Coupon`: A discount code.
- `discount_for(coupon, subtotal)`: Discount a coupon gives on a subtotal (never more than the subtotal).
- class `CouponBook`: The set of active coupons.
  - `add(self, coupon)`: 
  - `lookup(self, code)`: Find a coupon by code (case-insensitive); raises CouponError if unknown.
  - `apply(self, code, subtotal)`: Look up a coupon and return the discount it gives on subtotal.

### `app/errors.py`
Exception types for shopbill.

- class `AppError`: Base class for every error shopbill raises on purpose.
- class `ValidationError`: An argument or record failed validation.
- class `NotFoundError`: A product, SKU or record does not exist.
- class `CurrencyMismatchError`: Two amounts in different currencies were combined.
- class `InsufficientStockError`: A reservation asked for more units than are available.

### `app/inventory.py`
Stock levels and reservations.

- class `Inventory`: Tracks on-hand and reserved units per SKU.
  - `set_stock(self, sku, on_hand)`: Set the on-hand count for a SKU.
  - `on_hand(self, sku)`: Units physically in stock.
  - `reserved(self, sku)`: Units held for open carts.
  - `available(self, sku)`: Units that can still be reserved.
  - `reserve(self, sku, qty)`: Hold units for a cart.
  - `release(self, sku, qty)`: Return held units to available stock.
  - `commit(self, sku, qty)`: Ship reserved units: they leave both reserved and on-hand.
  - `restock(self, sku, qty)`: Add delivered units to on-hand stock.
  - `skus(self)`: 

### `app/invoice.py`
Invoices built from carts.

- class `InvoiceLine`: One billed line.
- class `Invoice`: A finalized bill.
  - `currency(self)`: 
  - `tax(self)`: Total tax over all lines.
  - `total(self)`: Amount due: subtotal minus discount plus tax.
  - `render(self)`: Render a plain-text invoice.
- `build_invoice(cart, number, region, issued_on, coupon)`: Build an invoice from a cart.
- `next_number(previous)`: Return the invoice number after `previous` ("INV-000001" if None).

### `app/legacy/__init__.py`


### `app/legacy/reports.py`
Sales reports (legacy module, still used by the nightly export).

- `daily_totals(sales)`: Revenue per day.
- `units_by_sku(sales)`: Units sold per SKU.
- `average_order_value(sales)`: Mean revenue per sale record.
- `print_summary(sales)`: 

### `app/log.py`
Logging setup shared by every shopbill module.

- `get_logger(name)`: Return a logger under the "shopbill" hierarchy.

### `app/money.py`
Money values stored as integer minor units (cents).

- class `Money`: An amount of money in a single currency.
  - `zero(cls, currency)`: Return a zero amount.
  - `parse(cls, text, currency)`: Parse a decimal string such as "12.50" into Money.
  - `is_zero(self)`: Return True if the amount is exactly zero.
  - `percent_bps(self, bps)`: Return a percentage of this amount, given in basis points.
  - `min(self, other)`: Return the smaller of two amounts in the same currency.
  - `format(self)`: Format for display, for example "$12.50" or "-€3.05".

### `app/storage.py`
Save and load catalogs and stock levels as JSON.

- `catalog_to_dict(catalog)`: 
- `catalog_from_dict(data)`: 
- `save_catalog(catalog, path)`: 
- `load_catalog(path)`: 
- `save_stock(inventory, path)`: 
- `load_stock(path)`: 

### `app/tax.py`
Sales tax and VAT rates, in basis points (1% = 100 bps).

- `rate_bps(region, tax_class)`: Return the tax rate for a region and tax class.
- `tax_for(amount, region, tax_class)`: Tax due on a net amount.
- `regions()`: Return the supported tax regions, sorted.

## 5b. Usage examples

Build a catalog and a cart:

```python
from app.catalog import Catalog, Product
from app.cart import Cart
from app.money import Money

catalog = Catalog("USD")
catalog.add(Product("PEN-01", "Blue pen", Money(150), "standard", ["office"]))
catalog.add(Product("BK-PY", "Python Basics", Money(2450), "books", ["book"]))
cart = Cart(catalog)
cart.add("PEN-01", 3)
cart.add("BK-PY")
assert cart.subtotal() == Money(2800)
```

Reserve stock while the customer pays:

```python
from app.inventory import Inventory

inv = Inventory()
inv.set_stock("PEN-01", 40)
inv.reserve("PEN-01", 3)
# ... payment succeeds ...
inv.commit("PEN-01", 3)
```

Build and render an invoice with a coupon:

```python
import datetime as dt
from app.discounts import Coupon
from app.invoice import build_invoice, next_number

coupon = Coupon("SPRING", percent_bps=1000)
invoice = build_invoice(cart, next_number("INV-000041"), "US-CA", dt.date.today(), coupon)
print(invoice.render())
```

Save and load a catalog:

```python
from app import storage

storage.save_catalog(catalog, "catalog.json")
catalog = storage.load_catalog("catalog.json")
```

Run the legacy report by hand (the nightly job does the same):

```python
from app.legacy import reports

sales = [{"sku": "PEN-01", "qty": 2, "price": 1.5, "day": "2026-01-02"}]
reports.print_summary(sales)
```

## 6. House conventions

These came out of the incidents in section 10 and the decisions in section 13.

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

## 7. Development workflow

Branches: create a branch from main named `<team>/<short-description>`, for example
`web/coupon-expiry`. Rebase on main before opening a pull request; we do not merge main into
feature branches. Squash-merge pull requests; the squash message is the pull request title.

Pull request checklist:
- [ ] The description says why the change is needed, not only what changed.
- [ ] Tests pass locally (`python -m pytest -q`).
- [ ] The owning team is requested as reviewer.
- [ ] For tax changes, a link to the official rate table is in the description.
- [ ] For app/legacy/ changes, the data team has been told.

Code style:
- Format with the default settings of the formatter configured in the editor; line length 110.
- Imports: standard library, then a blank line, then `app.` imports, each group sorted.
- Prefer dataclasses for records and plain classes for things with behavior.
- Type hints on new public functions; `from __future__ import annotations` at the top of modules
  that use the `X | None` syntax.
- Avoid one-letter names except loop indices and comprehension variables.
- Keep functions under about 40 lines; split helpers out with a leading underscore.

Local setup:
```
python3.11 -m venv .venv
. .venv/bin/activate
pip install pytest
python -m pytest -q
```

Editors: the repository has no editor configuration on purpose. Use whatever you like, but do not
commit editor files; .gitignore covers the common ones.

## 8. Release process

Releases are cut by finance engineering roughly every two to three months.

1. Make sure main is green.
2. Pick the version: minor for new features, patch for fixes only. We have not made a 1.0 yet.
3. Move the entries under the unreleased heading in the changelog into a new section with the
   version and date.
4. Bump `__version__` in app/__init__.py and `version` in pyproject.toml.
5. Tag the commit `vX.Y.Z` and push the tag.
6. The POS team vendors the tagged version into the POS image during their next build.
7. The web shop picks it up from the internal package index within a day.

Hotfixes: branch from the tag, fix, release a patch version, then cherry-pick the fix to main.

Version history:
- 0.4.0 (2026-10-02): discount allocation before tax, half-even rounding.
- 0.3.0 (2026-07-15): coupon book, reservations.
- 0.2.0 (2026-04-30): EU and UK tax rates, tag search.
- 0.1.0 (2026-02-11): first release used by the POS.

## 9. Deployment and the nightly export

shopbill itself is not deployed; it is a library. Three consumers matter:

POS image:
- Built weekly on Sunday night from a pinned shopbill tag.
- Runs offline; no network access at the till.
- Python 3.11 on Debian bookworm, 2 GB RAM terminals.

Web shop backend:
- Installs shopbill from the internal package index.
- Runs on Python 3.12 in containers, four workers per pod.
- Logs go to the central log store with a 30-day retention.

Nightly export:
- A cron job at 02:15 shop time runs `app.legacy.reports` over the previous day's sales.
- Its output is a CSV per day with columns day, sku, units, revenue.
- The finance data warehouse loads the CSV at 03:00; if the file is late, the load is skipped and
  the data team is paged.
- The export reads sales records as dicts with float prices because the POS database stores
  prices as decimals and the export converts them on read.

Environment variables:
- `SHOPBILL_LOG_LEVEL`: logging level for the shopbill logger hierarchy (default WARNING).
- `SHOPBILL_EXPORT_DIR`: where the nightly export writes its CSV files.
- `SHOPBILL_TZ`: time zone for the export's day boundaries (default Europe/Berlin).

## 10. On-call and incidents

The owning team of the affected area is on call during business hours. Out of hours, the platform
team is first responder and escalates.

Severity levels:
- P1: shops cannot sell, or invoices are wrong in a way customers see. Page immediately.
- P2: the web shop is degraded, or the nightly export failed. Page within 30 minutes.
- P3: anything else. Ticket for the next working day.

Runbook snippets:
- Wrong tax on invoices: check app/tax.py RATES against the official tables; if a rate changed
  recently, check the changelog and the release the POS image is pinned to.
- Stock goes negative: look for release() calls without a matching reserve() in the caller.
- Export missing: check the cron log on the export host and whether the previous day had sales.
- Invoice numbers out of order: the caller must serialize next_number() per shop.

Past incidents (summaries):
- 2026-03-14 (P1): a rounding change produced invoices one cent off in the UK. Fixed by moving to
  integer cents everywhere outside legacy code.
- 2026-05-02 (P2): the export wrote an empty file on a public holiday. The job now writes a header
  row even when there are no sales.
- 2026-08-21 (P2): a coupon with a minimum subtotal applied below the minimum because of a currency
  mix-up. Coupons now compare Money objects, which refuse mixed currencies.
- 2026-09-30 (P3): search missed products with accented names in the French shop. Not fixed yet.

## 11. Performance notes

The largest catalog in use has about 4,800 products; the largest cart seen had 212 lines. Nothing in
shopbill is performance-sensitive at that size, but keep these in mind:

- Catalog.search() is a linear scan. That is fine below about 50,000 products.
- build_invoice() is linear in the number of lines; rendering is the slowest part.
- Money objects are frozen dataclasses; creating millions of them in a loop takes a few seconds.
- Storage writes whole files; do not call save_catalog() in a loop.

Benchmarks (POS terminal, October 2026):

| Operation | Size | Time |
|---|---|---|
| Catalog.search | 4,800 products | 1.9 ms |
| build_invoice | 50 lines | 0.4 ms |
| Invoice.render | 50 lines | 0.7 ms |
| load_catalog | 4,800 products | 38 ms |

## 12. Security and privacy

- shopbill stores no personal data. Invoices carry no customer names; the caller adds them.
- Catalog JSON files are trusted input written by our own tools; do not load files from customers.
- Coupon codes are not secrets, but bulk coupon lists should not be committed to the repository.
- Logs must not contain card numbers or customer e-mail addresses. shopbill never sees them, so
  this mainly matters for callers that log invoices.
- Dependencies: none, by design. Do not add any without discussing it with the POS team, because
  the POS image is built offline.

## 13. History and design decisions

Why integer cents: early versions stored prices as floats and produced invoices that were one cent
off after discounts. Integer minor units make every sum exact; rounding happens only when a
percentage is applied, in one place.

Why basis points: rates such as 7.25% are exact as 725 bps, and integer multiplication keeps the
arithmetic exact until the single rounding step.

Why half-even rounding: finance asked for it to avoid a systematic upward bias across many lines.

Why allocate discounts before tax: VAT is due on the price actually paid, so each line's tax is
computed on its discounted amount.

Why a separate log module: the web shop wanted one switch for all shopbill output, so every logger
hangs under the "shopbill" logger.

Why no framework: the POS image is built offline and must stay small.

Why the legacy reports were not rewritten: the nightly export's CSV format is consumed by the
finance warehouse, and a rewrite was judged not worth the coordination in 2026.

Rejected ideas:
- A plugin system for tax regions: too much machinery for six regions.
- Storing the catalog in SQLite: callers already have databases; JSON is only for fixtures and the
  POS offline cache.
- Async APIs: nothing in shopbill does I/O except storage, which is called at startup.

## 14. FAQ

Q: Can a cart hold products in different currencies?
A: No. A cart has one currency, taken from the catalog by default.

Q: What happens when a coupon gives more than the subtotal?
A: The discount is capped at the subtotal, so totals never go negative.

Q: How do I add a tax region?
A: Add a row to RATES in app/tax.py with all four tax classes and get finance to approve it.

Q: Why does Money refuse float cents?
A: To catch the old float code paths early; see section 13.

Q: Where do invoice numbers come from?
A: The caller stores the last number per shop and calls next_number().

Q: Can I use shopbill from another language?
A: Not directly. The web shop exposes some of it over HTTP; ask the web shop team.

Q: Who approves a change to app/legacy/?
A: The data team, because of the nightly export.

Q: Is there a staging environment?
A: The web shop has one; the POS team tests on two spare terminals in the office.

Q: What Python versions are tested?
A: 3.11 and 3.12 in CI.

Q: How do I report a bug?
A: Open a ticket in the shopbill project with steps to reproduce and the shopbill version.

## Appendix A: tax rate tables

Rates are stored in basis points in app/tax.py. Finance checks them against the official tables
twice a year (January and July).

| Region | Standard | Reduced | Books | Exempt | Source checked |
|---|---|---|---|---|---|
| US-CA | 725 | 725 | 725 | 0 | 2026-07 |
| US-OR | 0 | 0 | 0 | 0 | 2026-07 |
| US-NY | 400 | 400 | 400 | 0 | 2026-07 |
| EU-DE | 1900 | 700 | see tax.py | 0 | 2026-07 |
| EU-FR | 2000 | 550 | 550 | 0 | 2026-07 |
| UK | 2000 | 500 | 0 | 0 | 2026-07 |

Notes:
- US rates are state rates only; local surcharges are handled by the web shop.
- Food in the reduced class covers tea; snacks are standard in some regions, which the caller
  handles by choosing the tax class per product.
- Books in the UK are zero-rated, which is not the same as exempt for reporting, but shopbill does
  not distinguish the two.

## Appendix B: continuous integration

CI runs on every push and pull request:

1. Lint with the default rules of the configured linter.
2. `python -m pytest -q` on Python 3.11 and 3.12.
3. A build of the source distribution, to catch packaging mistakes.
4. On main only: a smoke test that imports the package inside the POS base image.

A red main blocks releases. If CI is red for something unrelated to your change, tell the owning
team in the shared channel rather than re-running until it passes.

Typical CI times: lint 20 s, tests 15 s per Python version, build 10 s, POS smoke test 2 min.

## Appendix C: glossary of log messages

| Message | Level | Meaning |
|---|---|---|
| reserved N of SKU | DEBUG | A reservation succeeded |
| released N of SKU | DEBUG | A reservation was returned |
| committed N of SKU | INFO | Reserved units were sold |
| built invoice NUMBER total AMOUNT | INFO | An invoice was created |
| saved N products to PATH | INFO | A catalog was written |
| loaded N products from PATH | INFO | A catalog was read |

Set `SHOPBILL_LOG_LEVEL=INFO` to see the INFO messages; DEBUG is very chatty in the web shop.

## Appendix D: more questions

Q: Why are there two places that look like they define errors?
A: History. Some modules predate the errors module.

Q: Does shopbill handle returns?
A: No. Returns are handled by the POS, which issues a credit note through another service.

Q: Can I change the invoice layout?
A: The plain-text layout is used by the POS printer driver, which expects fixed widths. Talk to the
POS team first.

Q: How are prices rounded when a shop changes a price by a percentage?
A: The shop tools do it; shopbill only stores the resulting Money amount.

Q: What does the "exempt" tax class mean?
A: No tax is charged and the line is reported separately in the VAT return.

Q: Is the currency symbol list complete?
A: It covers the currencies the shops use. Others fall back to the ISO code.
