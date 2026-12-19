# Lendline team handbook

Welcome to Lendline. This file collects what the team knows about the service. Keep it open while you work.

## Who we are

Lendline is the loans service of a small public library. Members borrow copies, place holds, get reminders and pay
fines. The service replaced a card index and two spreadsheets. It is written in Python 3.12 with the standard library
only, and it stores its data in SQLite. The desk staff use it all day through a web front end that another team owns.

## How we work

We plan on Mondays and show what we built every second Friday. Small changes are better than big ones. Talk to the desk
before you change something they see. Write commit messages in the imperative, and say why in the body. If you are not
sure who owns something, ask in the team channel. We rotate support every week, and the person on support also looks
after dependency updates, of which there are few because we use only the standard library.

## A tour of the code

`docs/architecture.md` maps the modules. `web.py` holds the request and response classes, the router and the test client.
`app.py` creates the app and defines the routes. `auth.py` works out who is calling. `db.py` opens the database. Each
table family has one module for its business rules. `catalogue.py` talks to the old catalogue, `outbox.py` queues messages
and `audit.py` writes the audit log. Handlers stay thin. Business modules never import `app` or `web`.

## Working locally

You need Python 3.12 and nothing else. Start the API with `python -m lendline serve` and open http://127.0.0.1:8080. The
database file is created the first time. Delete it to start again. Run the whole test suite before you finish with
`python -m pytest -q`. The suite takes a few seconds.

## Things people ask

How do we make changes? A library rule that can change (a limit, a period, an amount) is a field in `lendline/config.py`, never a literal in the code. Its comment names who decides it, as in `# owner: head of lending`. A schema change goes in a new numbered file in `lendline/migrations/`. Never edit a migration that exists. Read the time from `ctx.clock`, never from `datetime` directly. New behavior gets a test in the `tests/test_<area>.py` file for its module. A new route gets a row in `docs/routes.md`.

## Releases

The platform team releases on Tuesdays and Thursdays at 10:00. Tell them before noon on the day before if a change needs
a migration to run for a long time. Releases are announced to the desk by email. We don't release in the week before the
summer reading campaign, because the desk is at its busiest then.

## Support

The support phone is answered from 09:00 to 17:00. Most questions are about fines. If a member asks why they can't
borrow, look at what they owe and how many loans they have. If the catalogue is slow, tell the integrations team, who
know the people that run it. Write down what you did in the support log, so the next person can pick it up.

## History

Version 1.0 had loans and returns. Version 1.1 added holds, 1.2 added fines, 1.3 added the outbox and 1.4 added the audit
log. The card index was scanned in the first year and is kept in the basement. The first version stored dates as text in
three formats, which took a long weekend to repair.
