# Changelog

## Unreleased
- New `Cart.is_empty()`.
- New `Money.parse()` reads decimal strings such as "12.50", ignoring thousands separators.
- New `tax.regions()` lists the supported tax regions.

## 0.4.0 (2026-10-02)
- Invoices allocate coupon discounts across lines before computing tax.
- `Money.percent_bps()` rounds half to even.

## 0.3.0 (2026-07-15)
- Added `CouponBook` with case-insensitive lookup.
- Inventory reservations: `reserve()`, `release()`, `commit()`.

## 0.2.0 (2026-04-30)
- Tax rates for EU-DE, EU-FR and UK.
- `Catalog.search()` matches tags as well as names.
