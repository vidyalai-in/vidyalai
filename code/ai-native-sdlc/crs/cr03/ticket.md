# Waive a fine

Let staff cancel a fine when there's a good reason.

## Interface

`POST /fines/{id}/waive` with `{"reason": "...", "amount_cents": 100}` returns the fine.
