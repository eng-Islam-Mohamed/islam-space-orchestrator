from pathlib import Path
import asyncio
import base64
import io
import subprocess
import time
import zipfile

import pytest
from starlette.testclient import TestClient
from rich.console import Console
from textual.widgets import Select, Static, TextArea
from textual_image._terminal import CellSize
from textual_image.widget import SixelImage

from islam_space_orchestrator import runners
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.sources import archive_files, checked_files, folder_files
from islam_space_orchestrator.store import Conflict
from islam_space_orchestrator.terminal import ConsoleDialog, Terminal
from islam_space_orchestrator.terminal_editor import CodeEditor
from islam_space_orchestrator.terminal_intro import LaunchScreen


@pytest.fixture
def engine(tmp_path):
    worker = Engine(tmp_path / "state", seed=False)
    yield worker
    worker.executor.shutdown(wait=True)


def project(engine):
    files = {"src/main.py": "def answer()\n    return 42\n", "native/main.c": "int main(void) { return 0; }\n"}
    return engine.store.add_project("Fixture", "editor", files)


def test_repair_records_actual_before_and_after_then_rolls_back(engine):
    work = project(engine)
    result = engine.start(work["id"], "repair", "", False, False, background=False)
    assert result["status"] == "completed"
    assert result["attempts"] == 1
    assert result["model_calls"] == 0
    assert result["metrics"]["languages"] == ["C", "Python"]
    assert result["checks"]["before"][0]["status"] == "failed"
    assert result["checks"]["after"][0]["status"] == "passed"
    assert result["changes"][0]["path"] == "src/main.py"
    assert "+def answer():" in result["changes"][0]["diff"]
    assert engine.store.project(work["id"])["files"] == work["files"]
    engine.store.apply(result["id"])
    assert engine.store.project(work["id"])["version"] == 2
    assert engine.store.project(work["id"])["files"]["src/main.py"].startswith("def answer():")
    engine.store.rollback(result["id"])
    assert engine.store.project(work["id"])["version"] == 3
    assert engine.store.project(work["id"])["files"] == work["files"]


def test_repair_retries_when_verification_fails(engine):
    work = engine.store.add_project("Two problems", "editor",
                                    {"main.py": "def one()\n    return 1\n\ndef two()\n    return 2\n"})
    result = engine.start(work["id"], "repair", "", False, False, background=False)
    assert result["attempts"] == 2
    assert result["status"] == "completed"
    assert result["checks"]["after"][0]["status"] == "passed"
    assert any("Checking repair attempt 2" == event["message"] for event in result["events"])


def test_concurrent_workspace_edits_prevent_stale_apply(engine):
    work = project(engine)
    result = engine.start(work["id"], "repair", "", False, False, background=False)
    engine.store.edit_project(work["id"], 1, {"src/main.py": "print(1)\n"})
    with pytest.raises(Conflict):
        engine.store.apply(result["id"])


def test_source_import_rejects_archive_traversal_and_ignores_credentials(tmp_path):
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as data:
        data.writestr("../outside.py", "print(1)")
    with pytest.raises(ValueError, match="Invalid workspace path"):
        archive_files(base64.b64encode(archive.getvalue()).decode())
    root = tmp_path / "example"
    root.mkdir()
    (root / ".env").write_text("SECRET=ignored", encoding="utf-8")
    (root / "module.py").write_text("answer = 42", encoding="utf-8")
    assert folder_files(str(root))[1] == {"module.py": "answer = 42"}
    with pytest.raises(ValueError, match="same workspace path"):
        checked_files({"Module.py": "x = 1", "module.py": "x = 2"})


def test_local_test_generator_writes_a_syntax_smoke_test(engine):
    work = engine.store.add_project("Testing", "editor", {"app.py": "value = 42\n"})
    result = engine.start(work["id"], "tests", "", False, False, background=False)
    test = result["changes"][0]["after"]
    compile(test, "test_islam_space_syntax.py", "exec")
    assert result["changes"][0]["path"] == "tests/test_islam_space_syntax.py"
    assert result["changes"][0]["before"] is None
    assert "app.py" in test


def test_hosted_metadata_never_identifies_upstream(tmp_path):
    engine = Engine(tmp_path, seed=False)
    engine.store.save_run({"id":"saved","model":"private/route","created":"2026"})
    assert engine.store.run("saved")["model"] == "hosted"
    assert engine.store.overview()["runs"][0]["model"] == "hosted"


def test_docker_is_never_replaced_with_host_execution(monkeypatch):
    monkeypatch.setattr(runners.shutil, "which", lambda _name: None)
    result = runners.verify({"test_app.py": "def test_case():\n    pass\n"}, True)
    assert any(check["status"] == "blocked" and check["name"] == "Python tests" for check in result)


def test_api_dashboard_import_run_download_and_origin(engine):
    with TestClient(web_app(engine), base_url="http://localhost") as client:
        assert client.get("/").status_code == 200
        assert client.get("/assets/app.js").status_code == 200
        denied = client.post("/api/projects", json={"source": "editor", "files": {"main.py": ""}},
                             headers={"Origin": "https://example.com"})
        assert denied.status_code == 403
        imported = client.post("/api/projects", json={"source": "editor", "name": "API example",
                               "files": {"main.py": "def sample()\n    return 7\n"}})
        assert imported.status_code == 201
        work = imported.json()
        started = client.post("/api/runs", json={"project_id": work["id"]})
        assert started.status_code == 202
        identifier = started.json()["id"]
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            result = client.get(f"/api/runs/{identifier}").json()
            if result["finished"]:
                break
            time.sleep(0.02)
        assert result["status"] == "completed"
        download = client.get(f"/api/runs/{identifier}/changes")
        assert download.status_code == 200
        assert '+def sample():' in download.text


def test_terminal_layout_and_numbered_menu(engine):
    async def exercise():
        work = project(engine)
        app = Terminal(engine, "http://127.0.0.1:8765", work["id"], motion=False)
        async with app.run_test(size=(146, 43)) as pilot:
            await pilot.pause()
            assert app.query_one("#pipeline")
            assert app.query_one("#summary-panel")
            await pilot.press("1")
            await pilot.pause()
            assert isinstance(app.screen, ConsoleDialog)
            await pilot.click("#confirm")
            await pilot.pause()
            assert app.run_id
            await pilot.press("4")
            await pilot.pause()
            assert app.query_one("#log-panel").border_title == "▤ Review report"

    asyncio.run(exercise())


def test_graphical_pipeline_updates_and_switches_to_text(engine, monkeypatch):
    monkeypatch.setattr("textual_image.widget.sixel.get_cell_size", lambda: CellSize(8, 16))

    async def exercise():
        work = project(engine)
        result = engine.start(work["id"], "repair", "", False, False, background=False)
        app = Terminal(engine, "http://127.0.0.1:8765", image_widget=SixelImage, motion=False)
        async with app.run_test(size=(120, 30)) as pilot:
            art = app.query_one("#pipeline-art", SixelImage)
            fallback = app.query_one("#pipeline")
            assert art.display and not fallback.display
            assert app.project_id is None and app.run_id is None
            assert app.pipeline_key.status == "ready"
            assert app.pipeline_key.percent == 0
            first_frame = art.image

            await pilot.press("5")
            app.screen.query_one("#history", Select).value = result["id"]
            await pilot.click("#confirm")
            await pilot.pause()
            assert art.image is not first_frame
            assert app.pipeline_key.status == "completed"
            assert (app.pipeline_key.files, app.pipeline_key.added, app.pipeline_key.removed) == (2, 1, 1)
            console = Console(file=io.StringIO(), color_system="truecolor", force_terminal=True)
            frame = app.screen._compositor.render_update(full=True).render_segments(console)
            assert frame.count("\x1bP") == 3

            await pilot.resize_terminal(78, 24)
            assert fallback.display and not art.display
            assert app.query_one("#step-repair").phase == "completed"
            await pilot.resize_terminal(120, 30)
            assert art.display and not fallback.display

    asyncio.run(exercise())


def test_timers_do_nothing_while_the_terminal_closes(engine, monkeypatch):
    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:8765", motion=False)
        close, ticks = app._close_all, []

        async def closing():
            closed = asyncio.create_task(close())
            while not closed.done():
                # A new window size in the last moment: every part has to be painted again.
                app.verdict_frame = app.state_key = app.pipeline_frame = None
                for tick in (app.refresh_state, app.paint_pipeline, app.tick_mesh):
                    tick()
                    ticks.append(tick)
                await asyncio.sleep(0)
            await closed

        monkeypatch.setattr(app, "_close_all", closing)
        async with app.run_test(size=(120, 30)):
            app.screen.add_class("meshing")
        assert ticks

    asyncio.run(exercise())


def test_terminal_intro_and_code_studio_run_a_typed_snippet(engine):
    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:8765")
        async with app.run_test(size=(120, 30)) as pilot:
            assert isinstance(app.screen, LaunchScreen)
            await pilot.press("enter")
            await pilot.press("7")
            assert isinstance(app.screen, CodeEditor)

            await pilot.press("f5")
            assert "Enter some source code" in str(app.screen.query_one("#code-error", Static).content)
            editor = app.screen.query_one(TextArea)
            await pilot.press("q", "1", "2", "=")
            assert editor.text == "q12="
            snippet = "def pasted()\n    return 42\n"
            editor.load_text(snippet)
            await pilot.press("escape")
            await pilot.press("7")
            assert app.screen.query_one(TextArea).text == snippet
            await pilot.press("f5")

            deadline = time.monotonic() + 4
            while time.monotonic() < deadline and app.pipeline_key.status != "completed":
                await pilot.pause(0.08)
            run = engine.store.run(app.run_id)
            assert engine.store.project(run["project_id"])["files"] == {"snippet.py": snippet}
            assert run["changes"][0]["after"] == "def pasted():\n    return 42\n"
            assert app.pipeline_key.status == "completed"
            assert run["model_calls"] == 0

    asyncio.run(exercise())

