"""First use: AI is on by default, signing in happens inside the app, and every window size stays usable."""

import asyncio
import re

import pytest
from starlette.testclient import TestClient
from textual.widgets import Button, Input, Static, TextArea

from islam_space_orchestrator import access, account, admin, cli, runners
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.pipeline_display import fit, width_for
from islam_space_orchestrator.store import state_directory
from islam_space_orchestrator.terminal import ConsoleDialog, Terminal
from islam_space_orchestrator.terminal_editor import CodeEditor
from islam_space_orchestrator.terminal_home import SignInDialog, Tick
from islam_space_orchestrator.workspace import Workspace

TOKEN = "iso_usr_" + "a" * 64
BROKEN = "def total(items)\n    return sum(items)\n"


@pytest.fixture
def cloud(tmp_path, monkeypatch):
    """A pretend account service on an empty home. Nothing leaves the test."""
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    saved = {}

    def credential(slot="user", value=None):
        if value is None:
            return saved.get(slot)
        saved[slot] = value

    def request(op, *, admin=False, token=None, **fields):
        if op == "login" and token != TOKEN:
            raise ValueError("invalid_token")
        return {"name": "sara", "used": 1, "quota": 20, "spent": .02, "budget": .3}

    for module in (access, admin):
        monkeypatch.setattr(module, "credential", credential)
        monkeypatch.setattr(module, "request", request)
    return saved


@pytest.fixture
def engine(cloud):
    worker = Engine(state_directory(), seed=True)
    yield worker
    worker.executor.shutdown()


@pytest.fixture
def shop(tmp_path):
    root = tmp_path / "shop"
    root.mkdir()
    (root / "main.py").write_text(BROKEN)
    return root


def test_ai_is_on_for_signed_in_people_until_they_turn_it_off(engine, cloud):
    assert not account.status(engine)["ai"]
    cloud["user"] = TOKEN
    assert account.status(engine)["ai"] and account.status(engine)["ai_choice"] is None
    account.remember(engine, ai=False)
    assert not account.status(engine)["ai"]
    account.remember(engine, ai=None)
    assert account.status(engine)["ai"]
    with pytest.raises(ValueError):
        account.remember(engine, budget=True)
    (engine.store.database.parent / "choices.json").write_text("[1")
    assert account.recall(engine) == {}


def test_a_custom_workspace_never_spends_the_saved_account(tmp_path, cloud):
    cloud["user"] = TOKEN
    worker = Engine(tmp_path / "elsewhere", seed=False)
    assert not account.status(worker)["ai"] and account.usage(worker) == {}
    worker.executor.shutdown()


def test_sign_in_moves_the_running_session_and_keeps_only_the_open_project(engine, shop):
    space = Workspace(engine.store)
    opened = space.link(str(shop))["project_id"]
    engine.store.add_project("Private", "files", {"a.py": "x = 1\n"})
    with pytest.raises(ValueError, match="not valid"):
        account.sign_in(engine, "iso_usr_wrong", opened)
    assert engine.store.project(opened) and not engine.switching
    result = account.sign_in(engine, TOKEN, opened)
    assert account.status(engine)["name"] == "sara" and account.status(engine)["ai"]
    names = {item["name"] for item in engine.overview()["projects"]}
    assert names == {"Signal Lab", "shop"}
    assert Workspace(engine.store).status(result["project_id"])["state"] == "linked"
    assert engine.start(result["project_id"], "repair", "", False, False, background=False)["status"] == "completed"
    assert account.sign_in(engine, TOKEN, "signal-lab")["project_id"] is None


def test_recent_project_skips_the_sample(engine):
    assert engine.recent_project() is None
    mine = engine.store.add_project("Mine", "files", {"a.py": "x = 1\n"})["id"]
    assert engine.recent_project() == mine


def test_session_api_signs_in_saves_choices_and_refuses_other_sites(engine, shop):
    client = TestClient(web_app(engine), base_url="http://127.0.0.1:8765")
    assert client.get("/api/session").json()["signed_in"] is False
    refused = client.post("/api/session/sign-in", json={"token": "iso_usr_wrong"})
    assert refused.status_code == 400 and "not valid" in refused.json()["detail"]
    for path in ("sign-in", "choices"):
        body = {"token": TOKEN} if path == "sign-in" else {"ai": True}
        assert client.post("/api/session/" + path, json=body, headers={"Origin": "http://evil.example"}).status_code == 403
    done = client.post("/api/session/sign-in", json={"token": TOKEN})
    assert done.status_code == 200 and done.json()["ai"] and TOKEN not in done.text
    assert client.get("/api/session/usage").json()["budget"] == .3
    assert client.post("/api/session/choices", json={"ai": False}).json()["ai"] is False
    assert client.get("/api/overview").status_code == 200
    container = TestClient(web_app(engine, container=True))
    assert container.get("/api/session").json()["signed_in"] is False
    assert container.post("/api/session/sign-in", json={"token": TOKEN}).status_code == 400


def test_a_save_is_recognized_until_it_is_undone(engine, shop):
    space = Workspace(engine.store)
    project = space.link(str(shop))["project_id"]
    run = engine.start(project, "repair", "", False, False, background=False)
    assert not space.saved(run)
    preview = space.preview(run["id"])
    done = space.commit(preview["id"], preview["confirmation"])
    assert space.saved(run) and space.status(project)["transactions"][0]["run_id"] == run["id"]
    app = Terminal(engine, "http://127.0.0.1:1", project, motion=False)
    assert app.next_step(run)[0] == "Saved to your folder"
    undo = space.rollback_preview(done["id"])
    space.rollback(undo["id"], undo["confirmation"])
    assert not space.saved(run) and (shop / "main.py").read_text() == BROKEN


def test_a_check_that_finds_problems_says_what_to_do_next(engine):
    files = {"main.py": BROKEN, "run.py": "import os\ndef go(name):\n    os.system(name)\n"}
    project = engine.store.add_project("Mine", "files", files)["id"]
    run = engine.start(project, "security", "", False, False, background=False)
    assert run["status"] == "needs_review"
    app = Terminal(engine, "http://127.0.0.1:1", project, motion=False)
    title, action, _ = app.next_step(run)
    assert title == "Problems found" and "main.py" in action and "1 can fix them" in action
    client = TestClient(web_app(engine), base_url="http://127.0.0.1:8765")
    found = client.get("/api/runs/" + run["id"]).json()["explained"]
    assert found["fixable"] and found["detail"] in action
    run["quality"]["reasons"].insert(0, "The daily budget is used up")
    assert app.next_step(run)[0] == "Needs your review" and "daily budget" in app.next_step(run)[1]


def test_tests_ready_explains_what_is_missing(monkeypatch):
    suite = {"main.py": "x = 1\n", "tests/test_main.py": "def test_x():\n    assert True\n"}
    assert runners.tests_ready({"main.py": "x = 1\n"})[1].startswith("No tests found")
    monkeypatch.setattr(runners.shutil, "which", lambda name: None)
    assert "Install Docker" in runners.tests_ready(suite)[1]


@pytest.mark.parametrize("columns,rows", [(60, 8), (90, 9), (160, 14), (230, 20)])
def test_pictures_keep_their_shape(columns, rows):
    cell = (10, 20)
    width, height = fit(3.2, columns, rows, cell)
    assert width <= columns and height <= rows
    assert abs(width * cell[0] / (height * cell[1]) / 3.2 - 1) < .15
    assert 820 <= width_for(columns, rows, cell) <= 2600


@pytest.mark.parametrize("size", [(80, 24), (100, 30), (120, 30), (150, 40), (190, 50), (240, 65)])
def test_every_window_size_shows_the_steps_the_logs_and_the_buttons(engine, cloud, shop, size):
    cloud["user"] = TOKEN
    project = Workspace(engine.store).link(str(shop))["project_id"]
    run = engine.start(project, "repair", "", False, False, background=False)

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", project, motion=False)
        async with app.run_test(size=size) as pilot:
            screen = app.screen.region
            await pilot.pause(0.2)
            home = app.query_one("#home")
            for step in ("home-project", "home-ai", "home-start"):
                assert home.region.contains_region(app.query_one("#" + step).region), step
            app.run_id = run["id"]
            app.refresh_state()
            await pilot.pause(0.2)
            assert app.query_one("#stream").region.height >= 5
            assert screen.contains_region(app.query_one("#verdict").region)
            await pilot.press("1")
            await pilot.pause(0.3)
            for button in app.screen.query(Button):
                if button.display and button.region.area:
                    assert screen.contains_region(button.region), button.id
            assert screen.contains_region(app.screen.query_one("#confirm").region)
            await pilot.press("escape")
            await pilot.press("8")
            await pilot.pause(0.3)
            assert screen.contains_region(app.screen.query_one("#disk-write").region)

    asyncio.run(exercise())


def test_start_window_has_ai_on_and_asks_once(engine, cloud, monkeypatch):
    cloud["user"] = TOKEN
    project = engine.store.add_project("Mine", "files", {"main.py": BROKEN})["id"]
    started = []
    monkeypatch.setattr(Terminal, "start_run", lambda self, *args, **options: started.append(options))

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", project, motion=False)
        async with app.run_test(size=(120, 40)) as pilot:
            for expected in (0, 1):
                await pilot.press("1")
                await pilot.pause(0.3)
                dialog = app.screen
                assert isinstance(dialog, ConsoleDialog) and dialog.query_one("#model", Tick).value
                await pilot.click("#confirm")
                await pilot.pause(0.3)
                if not expected:
                    assert not started and str(dialog.query_one("#confirm", Button).label) == "I agree, start"
                    await pilot.click("#confirm")
                    await pilot.pause(0.3)
                assert len(started) == expected + 1 and started[-1]["model"] is True

    asyncio.run(exercise())
    assert account.status(engine)["notice"]


@pytest.mark.parametrize("size", [(120, 40), (80, 24)])
@pytest.mark.parametrize("signed_in,choices,presses,uses_ai", [
    (True, {}, 2, True),                    # The first AI run asks once, then really uses AI.
    (True, {"notice": True}, 1, True),
    (True, {"ai": False}, 1, False),
    (False, {}, 1, False),
])
def test_write_code_uses_ai_exactly_when_it_says_so(engine, cloud, monkeypatch, size, signed_in, choices, presses, uses_ai):
    if signed_in:
        cloud["user"] = TOKEN
    account.remember(engine, **choices)
    started = []
    real = engine.start
    monkeypatch.setattr(engine, "start", lambda *args, **options: started.append(args[3]) or real(*args[:3], False, *args[4:], **{**options, "plan": None}))

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", motion=False)
        app.code_draft = ("main.py", BROKEN, "repair")
        async with app.run_test(size=size) as pilot:
            await pilot.pause(0.2)
            if isinstance(app.screen, SignInDialog):  # The first visit without an account.
                await pilot.press("escape")
                await pilot.pause(0.2)
            await pilot.press("7")
            await pilot.pause(0.2)
            editor = app.screen
            assert isinstance(editor, CodeEditor)
            assert ("AI agents ON" if uses_ai else "Free local check only") in str(editor.query_one("#code-shortcuts", Static).content)
            for left in range(presses - 1, -1, -1):
                assert not started
                await pilot.press("f5")
                await pilot.pause(0.2)
                if left:
                    button = editor.query_one("#run-code", Button)
                    assert str(button.label) == "I agree, start" and button.has_focus and app.screen is editor
                    assert "your code is sent to external AI services" in str(editor.query_one("#code-error", Static).content)
                    assert not account.status(engine)["notice"]
                    assert editor.query_one(TextArea).text == BROKEN
            assert started == [uses_ai] and app.screen is not editor
            assert app.use_model is uses_ai

    asyncio.run(exercise())
    assert account.status(engine)["notice"] is uses_ai


def test_closing_the_ai_notice_of_write_code_accepts_nothing(engine, cloud):
    cloud["user"] = TOKEN

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", motion=False)
        app.code_draft = ("main.py", BROKEN, "repair")
        async with app.run_test(size=(120, 40)) as pilot:
            for _ in range(2):  # Opening the window again asks again.
                await pilot.press("7")
                await pilot.pause(0.2)
                await pilot.press("f5")
                await pilot.pause(0.2)
                assert str(app.screen.query_one("#run-code", Button).label) == "I agree, start"
                await pilot.press("escape")
                await pilot.pause(0.2)
            assert app.run_id is None

    asyncio.run(exercise())
    assert not account.status(engine)["notice"]


def test_first_visit_offers_sign_in_or_free_use(engine):
    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", None, motion=False)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(0.3)
            assert isinstance(app.screen, SignInDialog)
            app.screen.query_one("#token", Input).value = "iso_usr_wrong"
            await pilot.click("#sign-in")
            await pilot.pause(0.5)
            assert "not valid" in str(app.screen.query_one("#token-error").render())
            app.screen.query_one("#token", Input).value = TOKEN
            await pilot.click("#sign-in")
            for _ in range(30):
                await pilot.pause(0.1)
                if not isinstance(app.screen, SignInDialog):
                    break
            assert not isinstance(app.screen, SignInDialog)
            assert app.account["ai"]

    asyncio.run(exercise())


def test_web_pages_never_keep_the_token():
    from islam_space_orchestrator.api import ASSETS
    script = (ASSETS / "guide.js").read_text(encoding="utf-8")
    assert not re.search(r"(local|session)Storage", script)
    page = (ASSETS / "index.html").read_text(encoding="utf-8")
    assert "/assets/guide.js" in page and "/assets/guide.css" in page


@pytest.mark.parametrize("code, badge, reason", [
    ("access_denied", "AI BLOCKED", "This account is blocked. Contact the operator."),
    ("expired", "AI EXPIRED", "This token has expired"),
    ("invalid_token", "AI TOKEN NOT VALID", "This token is not valid"),
    ("service_unreachable", "AI NOT REACHABLE", "The AI service did not answer"),
])
def test_a_refused_account_is_never_shown_as_on(engine, cloud, monkeypatch, capsys, code, badge, reason):
    cloud["user"] = TOKEN

    def refuse(op, **fields):
        raise ValueError(code)

    monkeypatch.setattr(access, "request", refuse)
    monkeypatch.setattr(admin, "request", refuse)
    client = TestClient(web_app(engine), base_url="http://127.0.0.1:8765")
    usage = client.get("/api/session/usage").json()
    assert reason in usage["error"] and "AI " + usage["state"].upper() == badge
    assert cli.main(["space", "orchestrator", "usage"]) == 1
    assert reason in " ".join(capsys.readouterr().err.split())

    async def console():
        app = Terminal(engine, "http://127.0.0.1:1", motion=False)
        async with app.run_test(size=(120, 40)) as pilot:
            await app.workers.wait_for_complete()
            app.refresh_state()
            await pilot.pause()
            text = str(app.query_one("#command").render()) + str(app.query_one("#home-text-ai").render())
        return text

    text = asyncio.run(console())
    assert badge in text and reason in text and "AI ON" not in text


@pytest.mark.parametrize("answer, state", [
    ({}, None),
    ({"enabled": False}, "Paused"),
    ({"used": 20}, "No runs left today"),
    ({"quota": 0}, "No runs"),
    ({"spent": .099}, "Budget used up"),
])
def test_an_active_account_says_what_it_can_still_do(engine, cloud, monkeypatch, capsys, answer, state):
    cloud["user"] = TOKEN
    receipt = {"name": "laptop", "used": 3, "quota": 20, "spent": .01, "budget": .1, "enabled": True, "configured": True, **answer}
    for module in (access, admin):
        monkeypatch.setattr(module, "request", lambda op, **fields: receipt)
    seen = account.usage(engine)
    assert seen.get("state") == state and bool(seen.get("error")) == bool(state) and seen["budget"] == .1
    assert cli.main(["space", "orchestrator", "usage"]) == 0
    said = " ".join(capsys.readouterr().out.split())
    assert "laptop active" in said and f"{receipt['used']}/{receipt['quota']} runs" in said
    assert not state or seen["error"][:30] in said
