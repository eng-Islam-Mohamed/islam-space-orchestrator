import json

names = {}
exec("".join(json.load(open("sales.ipynb", encoding="utf-8"))["cells"][1]["source"]), names)
assert (names["average"]([]), names["average"]([1, 3])) == (0, 2)
print("RIGHT")
