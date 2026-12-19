# Lendline

The loans service of a small public library: members borrow copies, place holds and pay fines. Python 3.12,
standard library only, SQLite. `docs/architecture.md` maps the modules.

## Every change

- A library rule that can change (a limit, a period, an amount) is a field in `lendline/config.py`, never a literal in
  the code. Its comment names who decides it, as in `# owner: head of lending`.
- A schema change goes in a new numbered file in `lendline/migrations/`. Never edit a migration that exists.
- Read the time from `ctx.clock`, never from `datetime` directly.
- New behavior gets a test in the `tests/test_<area>.py` file for its module.
- A new route gets a row in `docs/routes.md`.

## Commands

- Before you finish, run all the tests: `python -m pytest -q`
