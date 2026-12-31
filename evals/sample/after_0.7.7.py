import ast
import os
import sqlite3
import subprocess
import time

database = sqlite3.connect("shop.db")


def total(prices):
    result = 0
    for price in prices:
        result = result + price
    return result


def average(prices):
    if not prices:
        return 0.0
    return total(prices) / len(prices)


def discount(price, percent):
    return price - price * percent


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
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-"
    if not host or host.startswith("-") or any(ch not in allowed for ch in host):
        raise ValueError("invalid host")
    return subprocess.run(["ping", host], shell=False)


def read_prices(path):
    with open(path) as file:
        prices = []
        for line in file.readlines():
            prices.append(line)
        return prices


def positions(items, wanted):
    first_index = {}
    for index, name in enumerate(items):
        if name not in first_index:
            first_index[name] = index
    result = []
    for name in wanted:
        if name not in first_index:
            raise ValueError(f"{name!r} is not in list")
        result.append(first_index[name])
    return result


def common_items(first, second):
    result = []
    for a in first:
        for b in second:
            if a == b and a not in result:
                result.append(a)
    return result


def save_order(number):
    try:
        database.execute("INSERT INTO orders VALUES (?)", number)
    except sqlite3.Error:
        pass


def is_adult(age):
    return age > 18


def countdown(seconds):
    while seconds != 0:
        time.sleep(1)
        seconds = seconds - 2
