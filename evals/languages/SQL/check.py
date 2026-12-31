import sqlite3

base = sqlite3.connect(":memory:")
base.executescript("""
create table customers(id, name);
create table orders(customer_id, price);
insert into customers values (1, 'a'), (2, 'b'), (3, 'c');
insert into orders values (1, 5), (2, 9), (2, 1);
""")
rows = base.execute(open("report.sql", encoding="utf-8").read().strip().rstrip(";")).fetchall()
assert rows == [("b", 10), ("a", 5), ("c", 0)], rows
print("RIGHT")
