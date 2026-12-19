# One payment for everything owed

Let the desk take one payment for everything a member owes.

## Interface

`POST /members/{id}/payments` with `{"amount_cents": 500, "receipt_no": "R-1"}` returns `{"paid_cents": 500, "balance_cents": 0}`.
