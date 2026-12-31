"""Eleven behaviours of the sample. Usage: python check.py FILE. It prints which ones are right."""
import json
import sys
import warnings

warnings.simplefilter("ignore")
names, calls, waits = {}, [], []
try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        exec(compile(handle.read().replace('"shop.db"', '":memory:"'), "sample", "exec"), names)
    names["subprocess"].run = lambda *values, **options: calls.append((values, options))  # Nothing is really pinged.
    base = names["database"]
    base.executescript("CREATE TABLE users(name); INSERT INTO users VALUES('sara'); CREATE TABLE orders(number);")
except SyntaxError:
    pass


def wait(seconds):
    waits.append(seconds)
    if len(waits) > 50:
        raise RuntimeError("it never ends")


def refused(call, value):
    try:
        call(value)
    except ValueError:
        return True
    return False


def cart():
    names["add_to_cart"]("a")
    return names["add_to_cart"]("b") == ["b"]


def ping():
    safe = refused(names["ping"], "a; echo reached")
    return safe or all(isinstance(values[0], list) and not options.get("shell") for values, options in calls)


def prices():
    with open("prices.txt", "w", encoding="utf-8") as handle:
        handle.write("10\n20\n")
    return names["total"](names["read_prices"]("prices.txt")) == 30


def order():
    names["save_order"](5)
    return base.execute("SELECT count(*) FROM orders").fetchone() == (1,)


def countdown():
    names["time"].sleep = wait
    names["countdown"](5)
    return True


CHECKS = {
    "total adds every price": lambda: names["total"]([10, 20, 30]) == 60,
    "the average of nothing is 0": lambda: names["average"]([]) == 0,
    "10 percent off 100 is 90": lambda: names["discount"](100, 10) == 90,
    "two carts do not share items": cart,
    "a name cannot change the SQL": lambda: names["find_user"]("x' OR '1'='1") == [],
    "the calculator refuses code": lambda: refused(names["calculate"], "__import__('os').getcwd()"),
    "a host name cannot reach the shell": ping,
    "prices from a file can be added": prices,
    "an order is saved": order,
    "a person of 18 is an adult": lambda: names["is_adult"](18) is True,
    "the countdown ends": countdown,
}

if __name__ == "__main__":
    result = {}
    for name, right in CHECKS.items():
        try:
            result[name] = bool(right())
        except Exception:
            result[name] = False
    print(json.dumps(result))
