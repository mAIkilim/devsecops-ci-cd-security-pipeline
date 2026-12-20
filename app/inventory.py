from contextlib import closing
import sqlite3


def search_inventory(name: str):
    # The small synthetic inventory is held only for this demo request.
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
        connection.executemany(
            "INSERT INTO items (id, name) VALUES (?, ?)",
            [(1, "laptop"), (2, "monitor"), (3, "keyboard")],
        )
        rows = connection.execute(
            "SELECT id, name FROM items WHERE name = ? OR ? = '' ORDER BY id",
            (name, name),
        ).fetchall()
    return [{"id": item_id, "name": item_name} for item_id, item_name in rows]
