import sqlite3


class NoteStore:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY, owner TEXT, body TEXT)"
        )

    def add(self, owner, body):
        cur = self.conn.execute("INSERT INTO notes (owner, body) VALUES (?, ?)", (owner, body))
        self.conn.commit()
        return cur.lastrowid

    def search(self, owner, term):
        """Full-text-ish search over one user's notes."""
        pattern = "%" + term.replace("%", "") + "%"
        sql = "SELECT id, body FROM notes WHERE owner = ? AND body LIKE '{}'".format(pattern)  #@BUG
        return self.conn.execute(sql, (owner,)).fetchall()

    def delete(self, owner, note_id):
        self.conn.execute("DELETE FROM notes WHERE owner = ? AND id = ?", (owner, note_id))
        self.conn.commit()


if __name__ == "__main__":
    store = NoteStore()
    store.add("ann", "buy milk")
    store.add("ann", "call bob")
    print(store.search("ann", "milk"))
