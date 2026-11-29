import sqlite3

PAGE_SIZE = 20
SORT_COLUMNS = {"date": "created_at", "total": "total", "status": "status"}


def list_orders(conn, customer_id, sort="date", page=0):
    """Return one page of a customer's orders, sorted by the column the UI asks for."""
    column = SORT_COLUMNS.get(sort)
    if column is None:
        raise ValueError("unsupported sort key")
    sql = (
        "SELECT id, total, status, created_at FROM orders "
        "WHERE customer_id = ? "
        f"ORDER BY {column} DESC "
        "LIMIT ? OFFSET ?"
    )
    rows = conn.execute(sql, (customer_id, PAGE_SIZE, max(page, 0) * PAGE_SIZE)).fetchall()
    return [dict(zip(("id", "total", "status", "created_at"), r)) for r in rows]


def search_orders(conn, customer_id, term):
    pattern = "%" + term.replace("%", "").replace("_", "") + "%"
    sql = "SELECT id, status FROM orders WHERE customer_id = ? AND status LIKE ?"
    return conn.execute(sql, (customer_id, pattern)).fetchall()


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE orders (id INTEGER, customer_id INTEGER, total REAL, "
               "status TEXT, created_at TEXT)")
    db.execute("INSERT INTO orders VALUES (1, 5, 9.5, 'paid', '2026-01-02')")
    print(list_orders(db, 5, "total"), search_orders(db, 5, "pa"))
