# Lendline

The loans service of a small public library: members borrow copies, place holds, get reminders and pay fines.
Python 3.12, standard library only, SQLite for storage.

```
python -m pytest -q          # run the tests
python -m lendline serve     # start the API on http://127.0.0.1:8080
```

- `docs/architecture.md`: the modules and how a request flows through them.
- `docs/policies/`: the rules every change has to follow, each with an owner.
