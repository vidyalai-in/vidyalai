# Architecture

| Module | Job |
|---|---|
| `web.py` | Request, Response, router, WSGI adapter and the in-process test client |
| `app.py` | `create_app()`, the routes, and turning errors into JSON |
| `auth.py` | Who is calling: a member, or a member of staff |
| `db.py`, `migrations/` | SQLite connection and numbered SQL migrations, applied at start |
| `clock.py` | The only place that reads the time |
| `members.py`, `copies.py`, `loans.py`, `holds.py`, `fines.py` | One module per table family; business rules live here |
| `catalogue.py` | Client for the legacy catalogue, which owns titles and authors. Keeps what it fetched for six hours |
| `jobs.py` | Scheduled work: reminders, overdue notices, giving up uncollected holds |
| `reports.py` | Lists for the desk |
| `outbox.py` | Messages to members. Rows are picked up by the mail service; nothing is sent from here |
| `audit.py` | The audit log of staff actions |
| `config.py` | Loan rules that the library can change |

A request goes `web` -> `app` (route) -> a business module -> `db`. Handlers stay thin: they read the request,
call one function and return its result. Business modules never import `app` or `web`.

Scheduled work is exposed as `POST /jobs/<name>`. The hosting team's scheduler calls each job at 14:00 UTC and again at
14:30 UTC, with a staff identity, so that a failed call is made good. A job must be safe to call twice.

The library is at UTC-5 all year and opens from 09:00 to 20:00 local time, Monday to Saturday.

The mail service, the scheduler, the gateway and the catalogue belong to other teams. Four copies of this service run
behind the gateway and share one database. A write waits up to 5 seconds for another write to finish.

Each request runs in one transaction. An error rolls the whole request back.
