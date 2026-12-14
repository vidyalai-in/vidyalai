# Coupons and discounts

A `CouponBook` holds coupons by code (looked up case-insensitively). `CouponBook.apply(code, subtotal)`
returns the discount as `Money`. Invoices spread coupon discounts across lines before computing tax.

Back to the [documentation index](index.md).
