"""The red eye: the opening scene, the quick start, and the installers that draw it."""

import asyncio
import contextlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pytest
from typer.testing import CliRunner

from islam_space_orchestrator import awakening, cli
from islam_space_orchestrator.eye_art import Eye, cells
from islam_space_orchestrator.store import base_directory
from islam_space_orchestrator.terminal import Terminal
from islam_space_orchestrator.terminal_intro import LaunchScreen, Wake
from test_first_use import cloud, engine  # noqa: F401 (pytest fixtures)

ROOT = Path(__file__).parents[1]


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    return tmp_path / "home"


def test_the_eye_opens_and_stays_inside_its_field():
    for width, height in ((23, 18), (60, 40), (200, 90)):
        eye = Eye(width, height, width / 2 - .5, height / 2 - .5, width * .4, height * .35)
        lit = {}
        for wide in (0, .5, 1):
            points = [-1] * (width * height)
            eye.draw(points, 1000.5, wide, (.9, -.9))
            assert len(points) == width * height and max(points) <= 255
            lit[wide] = sum(point >= 0 for point in points)
            for column, row, sign, _ in cells(points, width, height):
                assert 0 <= column < width and 0 <= row < height // 2 and sign in "▀▄█"
        assert lit[0] < lit[1]


@pytest.mark.parametrize("size", [(44, 16), (80, 24), (120, 30), (210, 50)])
def test_every_moment_of_the_opening_scene_can_be_drawn(size):
    screen = awakening.Screen(*size)
    scene = awakening.Awakening(screen)
    front, back = awakening.codes("256")
    said = ""
    for step in range(0, 130, 3):
        screen.clear()
        scene.frame(screen, step / 10)
        said += "".join(sign for sign, _ in screen.tx.values())
        picture = screen.flush(front, back)
        assert "38;2;" not in picture
    assert "SEEYOURCODE." in said and ("AUDITOR" in said or size[0] < 60)


def test_the_opening_scene_plays_once_on_a_computer(home, monkeypatch):
    shown = []
    monkeypatch.setattr(awakening, "play", lambda *_: shown.append(1) or True)
    monkeypatch.setattr(awakening, "colours", lambda: "")
    assert not awakening.welcome() and not shown  # A window that cannot show it does not use up the first time.
    monkeypatch.setattr(awakening, "colours", lambda: "truecolor")
    assert awakening.welcome() and not awakening.welcome()
    assert shown == [1] and (base_directory() / ".intro-seen").exists()


def test_a_broken_scene_never_stops_the_app_and_is_not_tried_again(home, monkeypatch):
    def broken(*_):
        raise RuntimeError("no such colour")
    monkeypatch.setattr(awakening, "colours", lambda: "truecolor")
    monkeypatch.setattr(awakening, "play", broken)
    assert awakening.welcome() is False
    monkeypatch.setattr(awakening, "play", lambda *_: pytest.fail("It was tried again."))
    assert awakening.welcome() is False


def test_without_a_real_terminal_nothing_is_drawn(home, capsys):
    assert awakening.colours() == "" and awakening.play() is False and awakening.welcome() is False
    assert capsys.readouterr().out == ""
    result = CliRunner().invoke(cli.app, ["intro"])
    assert result.exit_code == 0 and "at least 44 columns and 16 rows" in result.output


@pytest.mark.parametrize("no_motion, first, expected", [(False, True, True), (False, False, False), (True, True, False)])
def test_the_app_opens_after_the_scene(engine, monkeypatch, no_motion, first, expected):  # noqa: F811
    opened = []
    monkeypatch.setattr(awakening, "welcome", lambda: first)
    monkeypatch.setattr(Terminal, "run", lambda self: opened.append(self.welcomed))
    monkeypatch.setattr(cli, "workspace", lambda **_: contextlib.nullcontext(engine))
    monkeypatch.delenv("ISLAM_NO_MOTION", raising=False)
    cli.open_app(no_motion=no_motion)
    assert opened == [expected]
    monkeypatch.setenv("ISLAM_NO_MOTION", "1")  # The same choice as in the installers.
    cli.open_app()
    assert opened == [expected, False]


def test_the_short_command_can_leave_the_movement_out(monkeypatch):
    asked = {}
    monkeypatch.setattr(cli, "open_app", lambda **options: asked.update(options))
    assert CliRunner().invoke(cli.app, ["start", "--no-motion"]).exit_code == 0 and asked["no_motion"] is True


@pytest.mark.parametrize("size", [(120, 30), (40, 10)])
def test_the_quick_eye_closes_by_itself(engine, size):  # noqa: F811
    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:8765")
        async with app.run_test(size=size) as pilot:
            assert isinstance(app.screen, LaunchScreen)
            await pilot.pause(.6)
            if isinstance(app.screen, LaunchScreen):
                eye = app.screen.query_one(Wake)
                assert any(eye.scene.px) and eye.render_line(0).cell_length == size[0]
            deadline = time.monotonic() + 8
            while isinstance(app.screen, LaunchScreen) and time.monotonic() < deadline:
                await pilot.pause(.1)
            assert not isinstance(app.screen, LaunchScreen)
    asyncio.run(exercise())


def test_after_the_opening_scene_the_quick_eye_is_left_out(engine):  # noqa: F811
    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:8765")
        app.welcomed = True
        async with app.run_test(size=(120, 30)):
            assert not isinstance(app.screen, LaunchScreen)
    asyncio.run(exercise())


@pytest.mark.skipif(os.name == "nt", reason="Needs a Unix terminal.")
def test_a_key_closes_the_scene_and_the_terminal_is_given_back(home):
    import fcntl
    import pty
    import select
    import struct
    import termios

    pid, line = pty.fork()
    if not pid:
        time.sleep(.3)
        os.environ.update(TERM="xterm-256color", COLORTERM="truecolor", PYTHONUTF8="1")
        os.environ.pop("NO_COLOR", None)
        os.execv(sys.executable, [sys.executable, "-m", "islam_space_orchestrator.cli", "intro"])
    fcntl.ioctl(line, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
    said, asked, deadline = b"", False, time.monotonic() + 30
    while time.monotonic() < deadline:
        if select.select([line], [], [], .2)[0]:
            try:
                said += os.read(line, 65536)
            except OSError:
                break
        if said.count(b"?2026h") > 5 and not asked:
            asked = os.write(line, b"\x1b") == 1
    assert os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) == 0, said[-500:]
    assert asked and said.rstrip().endswith(b"\x1b[?1049l") and said.rfind(b"?25h") > said.rfind(b"?25l")


@pytest.mark.skipif(not (ROOT / "website").is_dir(), reason="The installers are not part of this copy.")
def test_the_installers_can_leave_the_eye_out():
    for name in ("install.ps1", "install.sh"):
        script = (ROOT / "website/public" / name).read_bytes()
        assert script.isascii(), "Windows PowerShell reads other letters wrongly."
        assert b"ISLAM_NO_MOTION" in script and b"NO_COLOR" in script


@pytest.mark.skipif(os.name == "nt" or not shutil.which("awk") or not (ROOT / "website").is_dir(), reason="Needs awk.")
def test_the_installer_draws_the_eye_with_the_awk_of_this_computer(tmp_path):
    script = (ROOT / "website/public/install.sh").read_text(encoding="utf-8")
    drawing = script.split("drawing='", 1)[1].split("}'\n", 1)[0] + "}"
    (tmp_path / "step").write_text("4\n")
    result = subprocess.run(["awk", "-v", f"folder={tmp_path}", "-v", "colours=8", "-v", f"parent={os.getpid()}",
                             "-v", "rows=30", "-v", "cols=100", drawing], capture_output=True, stdin=subprocess.DEVNULL,
                            timeout=60, start_new_session=True)  # Without the terminal of the person who runs the tests.
    assert result.returncode == 0 and not result.stderr, result.stderr
    assert result.stdout.count(b"?2026h") > 10 and b"3 of 3   Checking" in result.stdout
