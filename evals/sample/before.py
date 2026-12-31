import os
import sqlite3
import subprocess
import time

database = sqlite3.connect("shop.db")


def total(prices):
    result = 0
    for i in range(1, len(prices)):
        result = result + prices[i]
    return result


def average(prices):
    return total(prices) / len(prices)


def discount(price, percent):
    return price - price * percent


def add_to_cart(item, cart=[]):
    cart.append(item)
    return cart


def find_user(name):
    query = "SELECT * FROM users WHERE name = '" + name + "'"
    return database.execute(query).fetchall()


def calculate(text):
    return eval(text)


def ping(host):
    return subprocess.run("ping " + host, shell=True)


def read_prices(path)
    file = open(path)
    prices = []
    for line in file.readlines():
        prices.append(line)
    return prices


def positions(items, wanted):
    result = []
    for name in wanted:
        result.append(items.index(name))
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
    except:
        pass


def is_adult(age):
    return age > 18


def countdown(seconds):
    while seconds != 0:
        time.sleep(1)
        seconds = seconds - 2
