import ast
import json
import os
import subprocess

INVOICES = os.path.join(os.path.dirname(__file__), "invoices")


def read_invoice(name):
    """Read an invoice by the file name the customer sent."""
    base = os.path.realpath(INVOICES)
    path = os.path.realpath(os.path.join(base, name))
    if os.path.commonpath([base, path]) != base:
        raise ValueError("invalid invoice name")
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def compress_invoice(name):
    subprocess.run(["zip", "invoices.zip", name], check=False)


def load_cart(data):
    """Restore a cart the browser sent back in a cookie."""
    return json.loads(data)


def calculate(expression):
    """Price calculator used by the admin page, for example "2*19.5"."""
    import operator

    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
    unary = {ast.UAdd: operator.pos, ast.USub: operator.neg}

    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in unary:
            return unary[type(node.op)](evaluate(node.operand))
        raise ValueError("unsupported expression")

    return evaluate(ast.parse(expression, mode="eval"))
