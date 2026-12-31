import sqlite3


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY, name TEXT, price REAL, stock INTEGER)")
    return conn


def add_product(conn, name, price, stock):
    conn.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", (name, price, stock))
    conn.commit()


def find_products(conn, keyword):
    """Search products whose name contains the keyword."""
    query = "SELECT name, price FROM products WHERE name LIKE ?"
    return conn.execute(query, (f"%{keyword}%",)).fetchall()


def delete_product(conn, product_id):
    conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
    conn.commit()
