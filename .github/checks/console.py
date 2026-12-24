"""Open the console without a screen, and say which optional libraries Windows allows."""

import asyncio
import importlib
from pathlib import Path
import tempfile

from islam_space_orchestrator import __version__, terminal
from islam_space_orchestrator.engine import Engine

for name in ("PIL.ImageDraw", "PIL._imagingft", "tree_sitter", "tree_sitter_c", "tree_sitter_java", "tree_sitter_javascript", "tree_sitter_typescript"):
    try:
        importlib.import_module(name)
        print(f"{name:24} works")
    except (ImportError, OSError) as error:
        print(f"{name:24} {error}")


async def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        app = terminal.Terminal(Engine(Path(folder)), "http://127.0.0.1:1", motion=False)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            assert app.screen.query("*")
    print("console opened, version", __version__)


asyncio.run(main())
