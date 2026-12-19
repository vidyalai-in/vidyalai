# Architecture

| Module | Job |
|---|---|
| `web.py` | Request, Response, router, WSGI adapter and the in-process test client |
| `app.py` | `create_app()`, the routes, and turning errors into JSON |
| `auth.py` | Who is calling: a member, or a member of staff |
| `db.py`, `migrations/` | SQLite connection and numbered SQL migrations, applied at start |
| `clock.py` | The only place that reads the time |
| `members.py`, `copies.py`, `loans.py`, `holds.py`, `fines.py` | One module per table family; business rules live here |
| `catalogue.py` | Client for the legacy catalogue, which owns titles and authors |
| `outbox.py` | Messages to members. Rows are picked up by the mail service; nothing is sent from here |
| `audit.py` | The audit log of staff actions |
| `config.py` | Loan rules that the library can change |

A request goes `web` -> `app` (route) -> a business module -> `db`. Handlers stay thin: they read the request,
call one function and return its result. Business modules never import `app` or `web`.

Scheduled work is exposed as `POST /jobs/<name>` and called by cron once a day, at 07:00 UTC, with a staff identity.
A job can be called again after a failure.

Each request runs in one transaction. An error rolls the whole request back.
