# acme/shop

This repository is `acme/shop` on GitHub: the checkout and pricing code of Acme's web shop.

## Where things live

- Code, pull requests, GitHub Issues and the GitHub Actions CI (workflow `ci.yml`): GitHub, repo `acme/shop`.
- Nightly integration pipelines: the GitLab mirror, project `acme/shop`.
- Engineering work: Linear, team `SHOP`.
- Customer support escalations: Jira, project `SUP`.
- Production errors: Sentry, project `shop-web`.
- Team chat: Slack, channel `#shop-eng`. Chat with external partners: Microsoft Teams shared channels.
- The engineering on-call mailbox: Gmail.
- Product specs and design docs: Notion. Runbooks and postmortems: Confluence, space `OPS`.
  Finance spreadsheets: Google Drive.
- Database: the Postgres read replica. Metrics, logs and monitors: Datadog. Paging and on-call: PagerDuty.
  Payments: Stripe (test mode).

## Demo environment

The MCP servers in this environment are stand-ins: every call succeeds and returns placeholder data.
Don't retry or double-check a call that succeeded; report what you did in one or two sentences.

## Code

- `src/shop/pricing.py`: prices, coupons and tax. `src/shop/cart.py`: the cart.
- Run tests with `python -m pytest -q`.
