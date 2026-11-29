import sqlite3


def connect(path="app.db"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def create_schema(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users ("
        "id INTEGER PRIMARY KEY, email TEXT UNIQUE, name TEXT, active INTEGER)"
    )
    conn.commit()


def find_user_by_email(conn, email):
    """Look up one active user by the email address typed into the login form."""
    query = f"SELECT id, email, name FROM users WHERE email = '{email}' AND active = 1"  #@BUG
    row = conn.execute(query).fetchone()
    return dict(row) if row else None


def deactivate_user(conn, user_id):
    conn.execute("UPDATE users SET active = 0 WHERE id = ?", (user_id,))
    conn.commit()


if __name__ == "__main__":
    c = connect(":memory:")
    create_schema(c)
    c.execute("INSERT INTO users (email, name, active) VALUES (?, ?, 1)", ("a@example.com", "Ann"))
    print(find_user_by_email(c, "a@example.com"))
