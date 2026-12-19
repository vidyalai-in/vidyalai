# Check in the night book drop

Let staff check in everything from the night book drop in one go.

## Interface

`POST /returns/bulk` with `{"copy_ids": [...]}` returns `{"items": [{"copy_id": 1, "result": "returned"}]}`, in the order scanned. `result` is `returned` or a short code for what went wrong.
