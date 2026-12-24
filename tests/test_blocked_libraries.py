"""Windows (Smart App Control) refuses unsigned compiled libraries on many computers. The app must work without them."""

from importlib.metadata import distribution
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

from islam_space_orchestrator import syntax_index
from islam_space_orchestrator.checked import Field, Invalid, Model

OPTIONAL = {"pillow", "tree-sitter", "tree-sitter-c", "tree-sitter-java", "tree-sitter-javascript", "tree-sitter-typescript"}

# Python stops here with the same error as on a protected computer.
BLOCK = """
import sys
class Blocked:
    def find_spec(self, name, path=None, target=None):
        if name.startswith(("PIL._", "tree_sitter", "pydantic", "fastapi")):
            raise ImportError("DLL load failed while importing " + name + ": An Application Control policy has blocked this file.")
sys.meta_path.insert(0, Blocked())
"""


def names(requirement):
    return re.match(r"[\w.-]+", requirement)[0].lower().replace("_", "-").replace(".", "-")


@pytest.mark.skipif(sys.platform != "win32", reason="Only Windows blocks unsigned files. Linux needs compiled files for its password store.")
def test_only_optional_libraries_contain_compiled_files():
    todo, seen = ["islam-space-orchestrator"], set()
    compiled = {}
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        try:
            found = distribution(name)
        except Exception:  # Needed on another system only.
            continue
        parts = [str(file) for file in found.files or [] if Path(str(file)).suffix in {".pyd", ".so", ".dll", ".dylib"}]
        if parts and name not in OPTIONAL:
            compiled[name] = parts
        todo += [names(item) for item in found.requires or [] if "extra ==" not in item]
    assert "starlette" in seen and not compiled


def blocked_run(tmp_path, code):
    environment = {**os.environ, "ISLAM_ORCHESTRATOR_HOME": str(tmp_path / "home"), "PYTHONUTF8": "1",
                   "PYTHONPATH": str(Path(__file__).parents[1])}
    return subprocess.run([sys.executable, "-c", BLOCK + code], capture_output=True, text=True, encoding="utf-8",
                          env=environment, timeout=100, cwd=tmp_path)


def test_the_app_analyzes_every_language_without_the_libraries(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    (project / "a.py").write_text("value = eval('1')\n")
    (project / "b.js").write_text('import x from "./c.js";\nfunction total(items) { return sum(items) }\n')
    (project / "C.java").write_text("class C {\n  int size() { return count(); }\n}\n")
    (project / "d.c").write_text('#include "d.h"\nint main(void) { return run(1); }\n')
    done = blocked_run(tmp_path, f"""
from islam_space_orchestrator.cli import main
sys.argv = ["islam", "space", "orchestrator", "run", "--repo", {str(project)!r}, "--json"]
main()
""")
    assert done.returncode == 0, done.stderr
    assert "Smart App Control" in done.stdout and '"status": "blocked"' not in done.stdout


def test_the_console_and_the_browser_version_open_without_the_libraries(tmp_path):
    done = blocked_run(tmp_path, """
import asyncio
from pathlib import Path
from unittest import mock
from starlette.testclient import TestClient
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator import terminal

class Screen:
    def isatty(self): return True
    def __getattr__(self, name): return getattr(sys.__stdout__, name)

engine = Engine(Path("state"))
with TestClient(web_app(engine), base_url="http://127.0.0.1") as client:
    assert client.get("/api/overview").status_code == 200
with mock.patch.object(sys, "stdin", Screen()), mock.patch.object(sys, "stdout", Screen()):
    assert terminal.terminal_image_widget() is None

async def main():
    app = terminal.Terminal(engine, "http://127.0.0.1:1", motion=False)
    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        print("opened")
asyncio.run(main())
""")
    assert "opened" in done.stdout, done.stderr


@pytest.mark.parametrize("path, code, symbols, calls, imports", [
    ("a.ts", 'import {b} from "./b";\n// function no() {}\nexport class Shop {\n  async pay(total: number): Promise<void> {\n    send("function hidden() {}");\n  }\n}\nconst add = (a: number) => a + 1;\n',
     [("Shop", 3, "class"), ("pay", 4, "method"), ("add", 8, "function")], [("send", 5)], ["./b"]),
    ("A.java", "import java.util.List;\npublic class A {\n  A(int n) { start(n); }\n  public List<String> names() throws Error { return load(); }\n}\n",
     [("A", 2, "class"), ("A", 3, "constructor"), ("names", 4, "method")], [("start", 3), ("load", 4)], ["java/util/List"]),
    ("a.c", '#include <stdio.h>\n#include "b.h"\nstruct point { int x; };\nstatic int *find(int a,\n    int b) {\n  if (a) return other(b);\n}\n',
     [("point", 3, "struct"), ("find", 4, "function")], [("other", 6)], ["./b.h"]),
])
def test_names_are_read_from_the_text_when_the_parser_is_blocked(monkeypatch, path, code, symbols, calls, imports):
    parsed = syntax_index.index(path, code)
    monkeypatch.setattr(syntax_index, "available", lambda kind: False)
    read = syntax_index.index(path, code)
    assert [(item["name"], item["line"], item["kind"]) for item in read["symbols"]] == symbols
    assert (read["calls"], read["imports"], read["incomplete"]) == (calls, imports, True)
    # The parser finds the same names on the same lines.
    assert {(item["name"], item["line"]) for item in parsed["symbols"]} == {(name, line) for name, line, _ in symbols}


class Part(Model, strict=True):
    size: int = Field(ge=1, le=9)


class Order(Model, strict=True):
    code: str = Field(pattern="[a-f0-9]{3}")
    parts: list[Part] = Field(min_length=1)
    note: str | None = None


@pytest.mark.parametrize("raw, place", [
    ([], ()), ({}, ("code",)), ({"code": "abc\n", "parts": [{"size": 1}]}, ("code",)), ({"code": 123, "parts": []}, ("code",)),
    ({"code": "abc", "parts": []}, ("parts",)), ({"code": "abc", "parts": [{"size": 10}]}, ("parts", 0, "size")),
    ({"code": "abc", "parts": [{"size": True}]}, ("parts", 0, "size")), ({"code": "abc", "parts": [{"size": "1"}]}, ("parts", 0, "size")),
    ({"code": "abc", "parts": [{"size": 1, "x": 1}]}, ("parts", 0, "x")), ({"code": "abc", "parts": [{"size": 1}], "x": 1}, ("x",)),
])
def test_wrong_data_is_refused_with_its_place(raw, place):
    with pytest.raises(Invalid) as error:
        Order.check(raw)
    assert error.value.loc == place


def test_right_data_is_kept():
    order = Order.check({"code": "abc", "parts": [{"size": 2}]})
    assert order.dump() == {"code": "abc", "parts": [{"size": 2}], "note": None}
    assert order.dump(given_only=True) == {"code": "abc", "parts": [{"size": 2}]}
