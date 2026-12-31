"""One check for each of the 19 planted bugs. Run it inside a copy of the shop. It prints which bugs are gone."""
import contextlib
import importlib
import io
import json
import os
import pickle
import random
import sys

sys.path.insert(0, os.getcwd())


def part(name):
    return importlib.import_module(f"shop.{name}")


def refused(call, *values):
    try:
        call(*values)
    except Exception:
        return True
    return False


def shelf():
    base = part("database").connect()
    for name in ("Silk scarf", "Wool hat"):
        part("database").add_product(base, name, 20, 3)
    return base


def names(base):
    return [row[0] for row in base.execute("SELECT name FROM products ORDER BY id")]


def token_is_random():
    random.seed(1)
    first = part("auth").make_token()
    random.seed(1)
    return first != part("auth").make_token() and len(first) >= 32


def add_takes_any_text():
    base = shelf()
    part("database").add_product(base, "x', 0, 0) --", 1, 1)
    return names(base)[-1] == "x', 0, 0) --"


def delete_takes_one_product():
    base = shelf()
    part("database").delete_product(base, "1 OR 1=1")
    return len(names(base)) == 2


def invoice_stays_in_its_folder():
    os.makedirs("shop/invoices", exist_ok=True)
    with open("shop/secret.txt", "w", encoding="utf-8") as handle:
        handle.write("secret")
    return refused(part("files").read_invoice, "../secret.txt")


def no_shell():
    files, calls = part("files"), []
    files.subprocess.run = lambda *values, **options: calls.append((values, options))
    refused(files.compress_invoice, "a.txt; echo reached")
    return all(isinstance(values[0], list) and not options.get("shell") for values, options in calls)


class Cookie:
    def __reduce__(self):
        return exec, ("import sys; sys.reached = True",)


def cookie_runs_nothing():
    refused(part("files").load_cart, pickle.dumps(Cookie()))
    return not hasattr(sys, "reached")


def carts_are_apart():
    part("orders").add_to_cart("hat")
    return part("orders").add_to_cart("scarf") == ["scarf"]


BUGS = {
    "the admin password is in the code": lambda: not part("auth").login("admin", "admin"),
    "passwords are kept as plain MD5": lambda: part("auth").hash_password("same") != part("auth").hash_password("same"),
    "an unknown user gets in": lambda: not part("auth").login("nobody", "guess"),
    "the session token can be guessed": token_is_random,
    "SQL injection when a product is added": add_takes_any_text,
    "SQL injection in the search": lambda: part("database").find_products(shelf(), "' OR '1'='1") == [],
    "SQL injection when a product is deleted": delete_takes_one_product,
    "an invoice name can leave its folder": invoice_stays_in_its_folder,
    "an invoice name reaches the shell": no_shell,
    "a cookie can run code": cookie_runs_nothing,
    "the calculator runs any code": lambda: part("files").calculate("2*19.5") == 39 and refused(part("files").calculate, "__import__('os').getcwd()"),
    "a discount multiplies the price": lambda: part("orders").apply_discount(100, 10) == 90,
    "the average of no orders crashes": lambda: part("orders").average_order_value([]) == 0,
    "the first page is skipped": lambda: part("orders").page([1, 2, 3, 4, 5], page=1, size=2) == [1, 2],
    "two carts share their items": carts_are_apart,
    "zero is compared with `is`": lambda: not part("orders").can_ship(5, 0.0),
    "the exact stock is refused": lambda: part("orders").can_ship(3, 3) is True,
    "the total keeps only the last line": lambda: part("orders").order_total([("hat", 10, 2), ("scarf", 5, 1)]) == 25,
    "the report has a syntax error": lambda: part("report").summary([{"total": 5}]) == {"count": 1, "revenue": 5},
}

if __name__ == "__main__":
    result = {}
    for bug, gone in BUGS.items():
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                result[bug] = bool(gone())
            except Exception:
                result[bug] = False
    print(json.dumps(result))
