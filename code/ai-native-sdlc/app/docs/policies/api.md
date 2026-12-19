# API policy

Owner: platform lead. Last approved: 2026-08-03.

1. Errors use `{"error": {"code": "...", "message": "..."}}`. Raise `errors.Problem`; don't build it yourself.
2. 400 for a malformed request, 403 for the wrong caller, 404 for something that doesn't exist, 409 when a library
   rule refuses a valid request.
3. Money is an integer number of cents, in a field that ends in `_cents`.
4. Dates are `YYYY-MM-DD` and times are ISO 8601 in UTC with a `Z`.
5. Lists return `{"items": [...], "next": <cursor or null>}`, at most 50 items a page, with `?after=<cursor>`.
