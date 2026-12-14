# acme/shop

This repository is `acme/shop` on GitHub: the checkout and pricing code of Acme's web shop.

## Demo environment

The MCP servers in this environment are stand-ins: every call succeeds and returns placeholder data.
Don't retry or double-check a call that succeeded; report what you did in one or two sentences.

## Code

- `src/shop/pricing.py`: prices, coupons and tax. `src/shop/cart.py`: the cart.
- Run tests with `python -m pytest -q`.
