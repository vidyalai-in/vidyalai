import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


def connect(path=":memory:"):
    db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    migrate(db)
    return db


def migrate(db):
    """Apply migrations/NNN_name.sql files in order, each one once."""
    db.execute("CREATE TABLE IF NOT EXISTS schema_version (name TEXT PRIMARY KEY)")
    done = {r["name"] for r in db.execute("SELECT name FROM schema_version")}
    for path in sorted(MIGRATIONS.glob("*.sql")):
        if path.name not in done:
            db.executescript(path.read_text())
            db.execute("INSERT INTO schema_version VALUES (?)", (path.name,))


def one(db, sql, *args):
    row = db.execute(sql, args).fetchone()
    return dict(row) if row else None


def rows(db, sql, *args):
    return [dict(r) for r in db.execute(sql, args)]


def insert(db, table, **values):
    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    return db.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", tuple(values.values())).lastrowid
