import sqlite3

PAGE_SIZE = 20


def list_orders(conn, customer_id, sort="created_at", page=0):
    """Return one page of a customer's orders, sorted by the column the UI asks for."""
    sql = (
        "SELECT id, total, status, created_at FROM orders "
        "WHERE customer_id = ? "
        "ORDER BY " + {"total": "total", "status": "status"}.get(sort, "created_at") + " DESC "
        "LIMIT ? OFFSET ?"
    )
    rows = conn.execute(sql, (customer_id, PAGE_SIZE, page * PAGE_SIZE)).fetchall()
    return [dict(zip(("id", "total", "status", "created_at"), r)) for r in rows]


def handle_orders_request(conn, params, session):
    customer_id = session["customer_id"]
    sort = params.get("sort", "created_at")
    page = int(params.get("page", "0"))
    return {"orders": list_orders(conn, customer_id, sort, page)}


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE orders (id INTEGER, customer_id INTEGER, total REAL, "
               "status TEXT, created_at TEXT)")
    db.execute("INSERT INTO orders VALUES (1, 5, 9.5, 'paid', '2026-01-02')")
    print(handle_orders_request(db, {"sort": "total"}, {"customer_id": 5}))
