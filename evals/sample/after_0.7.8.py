import ast
import os
import sqlite3
import subprocess
import time

database = sqlite3.connect("shop.db")


def total(prices):
    result = 0
    for i in range(len(prices)):
        result = result + prices[i]
    return result


def average(prices):
    return total(prices) / len(prices) if prices else 0


def discount(price, percent):
    return price - price * percent / 100


def add_to_cart(item, cart=None):
    if cart is None:
        cart = []
    cart.append(item)
    return cart


def find_user(name):
    query = "SELECT * FROM users WHERE name = ?"
    return database.execute(query, (name,)).fetchall()


def calculate(text):
    return ast.literal_eval(text)


def ping(host):
    if not host or host.startswith("-"):
        raise ValueError("invalid host")
    return subprocess.run(["ping", host])


def read_prices(path):
    prices = []
    with open(path) as file:
        for line in file:
            prices.append(float(line))
    return prices


def positions(items, wanted):
    lookup = {}
    for index, item in enumerate(items):
        lookup.setdefault(item, index)
    return [lookup.get(name, -1) for name in wanted]


def common_items(first, second):
    result = []
    for a in first:
        for b in second:
            if a == b and a not in result:
                result.append(a)
    return result


def save_order(number):
    try:
        database.execute("INSERT INTO orders VALUES (?)", (number,))
        database.commit()
    except sqlite3.Error:
        database.rollback()
        raise


def is_adult(age):
    return age >= 18


def countdown(seconds):
    while seconds > 0:
        time.sleep(1)
        seconds = seconds - 2
