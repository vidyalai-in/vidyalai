import json
import sqlite3


def get_products(conn, ids):
    """Fetch several products at once for the cart page."""
    if not ids:
        return []
    id_list = ",".join("?" for _ in ids)
    sql = "SELECT id, name, price FROM products WHERE id IN (%s)" % id_list
    return [
        {"id": r[0], "name": r[1], "price": r[2]}
        for r in conn.execute(sql, ids).fetchall()
    ]


def cart_handler(conn, query_string):
    # query_string looks like "ids=3,8,12"
    params = dict(part.split("=", 1) for part in query_string.split("&") if "=" in part)
    ids = [i for i in params.get("ids", "").split(",") if i]
    products = get_products(conn, ids)
    total = sum(p["price"] for p in products)
    return json.dumps({"items": products, "total": round(total, 2)})


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL)")
    db.executemany("INSERT INTO products VALUES (?, ?, ?)",
                   [(3, "pen", 1.5), (8, "pad", 3.0), (12, "ink", 7.25)])
    print(cart_handler(db, "ids=3,8"))
