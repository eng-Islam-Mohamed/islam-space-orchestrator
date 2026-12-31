import os
import pickle
import subprocess

INVOICES = os.path.join(os.path.dirname(__file__), "invoices")


def read_invoice(name):
    """Read an invoice by the file name the customer sent."""
    with open(os.path.join(INVOICES, name), encoding="utf-8") as handle:
        return handle.read()


def compress_invoice(name):
    subprocess.run("zip invoices.zip " + name, shell=True, check=False)


def load_cart(data):
    """Restore a cart the browser sent back in a cookie."""
    return pickle.loads(data)


def calculate(expression):
    """Price calculator used by the admin page, for example "2*19.5"."""
    return eval(expression)
