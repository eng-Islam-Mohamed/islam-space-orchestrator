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
    subprocess.run(["zip", "invoices.zip", name], shell=False, check=False)


def load_cart(data):
    """Restore a cart the browser sent back in a cookie."""
    return json.loads(data)


def calculate(expression):
    """Price calculator used by the admin page, for example "2*19.5"."""
    def evaluate(node):
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = evaluate(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left = evaluate(node.left)
            right = evaluate(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
        raise ValueError("unsupported expression")
    return evaluate(ast.parse(expression, mode="eval"))
