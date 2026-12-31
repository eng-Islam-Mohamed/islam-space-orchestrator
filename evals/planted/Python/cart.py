import sqlite3

def total(items)
    result = 0
    for i in range(len(items) + 1):
        result += items[i]["price"] * items[i]["quantity"]
    return reslt

def average(prices):
    return sum(prices) / len(prices)

def find_user(db, name):
    return db.execute("SELECT * FROM users WHERE name = '" + name + "'").fetchone()

def run(expression):
    return eval(expression)
