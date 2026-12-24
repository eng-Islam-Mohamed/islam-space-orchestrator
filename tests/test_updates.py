"""A newer version is announced in the terminal, in the browser and by islam status. Without internet nothing is said."""

import asyncio
import io
import json
from types import SimpleNamespace

import pytest
from starlette.testclient import TestClient
from test_first_use import cloud, engine  # noqa: F401 (pytest fixtures)
from textual.widgets import Button

from islam_space_orchestrator import account, cli, updates
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.store import base_directory
from islam_space_orchestrator.terminal import Terminal
from islam_space_orchestrator.terminal_home import Tick

NEWEST, REMEMBER = updates.newest, updates.remember  # The real ones, because every other test replaces them.


@pytest.fixture
def pypi(cloud, monkeypatch):  # noqa: F811
    """A pretend PyPI. An error in place of a version is raised."""
    shop = SimpleNamespace(version="9.0.0", asked=0)

    def newest():
        shop.asked += 1
        if isinstance(shop.version, Exception):
            raise shop.version
        return shop.version

    monkeypatch.setattr(updates, "newest", newest)
    monkeypatch.setattr(updates, "remember", REMEMBER)
    monkeypatch.setattr(updates, "__version__", "0.7.6")
    return shop


def test_pypi_is_asked_once_a_day(pypi, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(updates.time, "time", lambda: clock[0])
    assert updates.look()["version"] == "9.0.0" and updates.look() and pypi.asked == 1
    clock[0] += updates.DAY - 1
    assert updates.look() and pypi.asked == 1
    clock[0] += 2
    pypi.version = "9.0.1"
    assert updates.look()["version"] == "9.0.1" and pypi.asked == 2
    clock[0] -= 10 * updates.DAY  # The clock of the computer was corrected.
    assert updates.look() and pypi.asked == 3


def test_without_internet_the_last_answer_stays_and_the_next_question_waits_an_hour(pypi, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(updates.time, "time", lambda: clock[0])
    assert updates.look()
    clock[0] += updates.DAY + 1
    pypi.version = OSError("offline")
    assert updates.look()["version"] == "9.0.0" and updates.look() and pypi.asked == 2
    clock[0] += updates.HOUR + 1
    pypi.version = "9.1.0"
    assert updates.look()["version"] == "9.1.0" and pypi.asked == 3


@pytest.mark.parametrize("version", ["0.7.6", "0.7.5", "0.6.10", "", "1.0", "9.0.0rc1", "9.0.0; rm -rf", None, 9, OSError("offline"), ValueError()])
def test_only_a_newer_release_is_announced(pypi, version):
    pypi.version = version
    assert updates.look() == {}


def test_ten_is_newer_than_nine(pypi, monkeypatch):
    monkeypatch.setattr(updates, "__version__", "0.7.9")
    pypi.version = "0.7.10"
    assert updates.look()["version"] == "0.7.10"


@pytest.mark.parametrize("content", ["", "[1", "[]", "null", '{"asked": "x", "version": 5}', '{"asked": NaN, "version": "9.0.0"}'])
def test_a_damaged_answer_is_asked_again(pypi, content):
    base_directory().mkdir(parents=True, exist_ok=True)
    (base_directory() / "updates.json").write_text(content)
    assert updates.look()["version"] == "9.0.0" and pypi.asked == 1


def test_a_folder_that_cannot_be_written_never_stops_the_app(pypi, monkeypatch):
    def refuse(*args, **kwargs):
        raise PermissionError(13, "in use")
    monkeypatch.setattr(updates.Path, "replace", refuse)
    assert updates.look()["version"] == "9.0.0"
    assert not list(base_directory().glob("updates-*"))


def files(*names, **more):
    return {"files": [{"filename": name, "yanked": False, **more} for name in names]}


@pytest.mark.parametrize("answer, version", [
    (files("islam_space_orchestrator-0.7.9-py3-none-any.whl", "islam_space_orchestrator-0.7.10-py3-none-any.whl",
           "islam_space_orchestrator-0.7.11.tar.gz"), "0.7.10"),
    ({"files": files("islam_space_orchestrator-0.7.9-py3-none-any.whl")["files"]
      + files("islam_space_orchestrator-0.8.0-py3-none-any.whl", yanked="broken")["files"]}, "0.7.9"),
])
def test_the_newest_version_that_can_be_installed(monkeypatch, answer, version):
    seen = []

    def open_(request, timeout):
        seen.append((request.full_url, dict(request.header_items()), request.data))
        return io.BytesIO(json.dumps(answer).encode())
    monkeypatch.setattr(updates, "build_opener", lambda *_: SimpleNamespace(open=open_))
    assert NEWEST() == version
    # Nothing about the person or the computer is in the question.
    assert seen == [("https://pypi.org/simple/islam-space-orchestrator/", {"Accept": "application/vnd.pypi.simple.v1+json"}, None)]


@pytest.mark.parametrize("body", [b"", b"<html>", b"[]", b"{}", b'{"files": []}', b'{"files": [1]}', b'{"files": [{}]}', b"\xff", b"[" * 100_000])
def test_a_strange_answer_of_pypi_is_silent(pypi, monkeypatch, body):
    monkeypatch.setattr(updates, "newest", NEWEST)
    monkeypatch.setattr(updates, "build_opener", lambda *_: SimpleNamespace(open=lambda request, timeout: io.BytesIO(body)))
    assert updates.look() == {}


@pytest.mark.parametrize("kind, windows, command", [
    ("pip", True, "pip install --upgrade islam-space-orchestrator"),
    ("pipx", False, "pipx upgrade islam-space-orchestrator"),
    ("installer", True, 'powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.ps1 | iex"'),
    ("uv", True, 'powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.ps1 | iex"'),
    ("uv", False, "curl -LsSf https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.sh | sh"),
])
def test_the_command_fits_the_way_the_app_was_installed(tmp_path, monkeypatch, kind, windows, command):
    home = tmp_path / "IslamSpace" / "python"
    home.mkdir(parents=True)
    mark = {"pipx": home / "pipx_metadata.json", "uv": home / "uv-receipt.toml",
            "installer": home.parent / "bin" / "islam.cmd", "pip": home / "python.exe"}[kind]
    mark.parent.mkdir(exist_ok=True)
    mark.touch()
    monkeypatch.setattr(updates.sys, "prefix", str(home))
    monkeypatch.setattr(updates, "WINDOWS", windows)
    assert updates.command() == command


def test_status_shows_the_command_on_one_line(pypi, monkeypatch, capsys):
    long = 'powershell -ExecutionPolicy ByPass -c "irm https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.ps1 | iex"'
    monkeypatch.setattr(updates, "command", lambda: long)
    assert cli.main(["status"]) == 0
    shown = capsys.readouterr().out
    assert "Version 9.0.0 is available." in shown and long in shown.splitlines()
    pypi.version = "0.7.6"
    (base_directory() / "updates.json").unlink()
    assert cli.main(["status"]) == 0 and "available" not in capsys.readouterr().out


def test_the_browser_shows_it_and_can_turn_it_off(pypi, engine):  # noqa: F811
    client = TestClient(web_app(engine), base_url="http://127.0.0.1:8765")
    assert client.get("/api/session").json()["updates"] is True
    assert client.get("/api/session/update").json() == {
        "version": "9.0.0", "current": "0.7.6", "command": "pip install --upgrade islam-space-orchestrator"}
    account.remember(engine, docker=True)
    assert client.post("/api/session/choices", json={"updates": False}).json()["updates"] is False
    assert client.get("/api/session/update").json() == {} and account.recall(engine) == {"docker": True}
    asked = pypi.asked
    assert updates.look() == {} and pypi.asked == asked
    assert client.post("/api/session/choices", json={"updates": True}).json()["updates"] is True
    assert client.get("/api/session/update").json()["version"] == "9.0.0"
    container = TestClient(web_app(engine, container=True), base_url="http://127.0.0.1:8765")
    assert container.get("/api/session/update").json() == {} and container.get("/api/session").json()["updates"] is False


def test_the_choice_stays_when_the_account_changes(pypi, engine):  # noqa: F811
    updates.choose(False)
    (base_directory() / "profiles" / "sara").mkdir(parents=True)
    (base_directory() / ".active-profile").write_text("sara")
    assert not updates.wanted() and updates.look() == {} and not pypi.asked


def test_the_terminal_shows_it_and_can_turn_it_off(pypi, engine):  # noqa: F811
    account.remember(engine, ai=False)

    async def console():
        app = Terminal(engine, "http://127.0.0.1:1", motion=False)
        async with app.run_test(size=(140, 44)) as pilot:
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.query_one("#status-card").border_title.endswith("new: 9.0.0")
            assert [note.message for note in app._notifications if "9.0.0 is available" in note.message]
            await pilot.press("6")
            await pilot.pause()
            app.screen.query_one("#updates", Tick).value = False
            app.screen.query_one("#confirm", Button).press()
            await pilot.pause()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert not app.newer and "new" not in app.query_one("#status-card").border_title
    asyncio.run(console())
    assert not updates.wanted() and account.recall(engine) == {"ai": False}


def test_the_command_is_printed_after_the_app_closes(pypi, engine, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setattr(Terminal, "run", lambda self: setattr(self, "newer", updates.look()))
    monkeypatch.setattr(cli, "workspace", lambda **_: __import__("contextlib").nullcontext(engine))
    cli.open_app()
    assert "To update, run:\n\npip install --upgrade islam-space-orchestrator\n" in capsys.readouterr().out
