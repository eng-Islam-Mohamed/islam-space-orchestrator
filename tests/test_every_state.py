"""Every state a person can meet: a refused account, a closed window, a wrong ID, a small window and the short commands."""

import asyncio
from http.client import IncompleteRead
import io
import json
import re
import sqlite3
import time
from urllib.error import HTTPError, URLError

from keyring.errors import KeyringError
import pytest
from starlette.testclient import TestClient
from test_first_use import BROKEN, TOKEN, cloud, engine, shop  # noqa: F401 (pytest fixtures)
from textual.widgets import Button, Static

from islam_space_orchestrator import access, account, admin, cli, quality, server
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.engine import EXAMPLE, Engine
from islam_space_orchestrator.messages import explain
from islam_space_orchestrator.store import Store, state_directory
from islam_space_orchestrator.terminal import ConsoleDialog, Terminal
from islam_space_orchestrator.terminal_disk import DiskDialog
from islam_space_orchestrator.terminal_editor import CodeEditor
from islam_space_orchestrator.terminal_home import SignInDialog
from islam_space_orchestrator.workspace import Workspace

CREDENTIAL, REQUEST = access.credential, access.request  # The real ones, because the fixtures replace them.


@pytest.fixture
def answers(cloud, monkeypatch):
    """Lets a test choose what the service answers for each operation. A text is a refusal."""
    replies = {}

    def request(op, *, admin=False, token=None, **fields):
        reply = replies.get(op, replies.get("*", {"name": "sara", "used": 1, "quota": 20, "spent": .02, "budget": .3}))
        if callable(reply):
            reply = reply(fields)
        if isinstance(reply, str):
            raise access.InferenceError(reply, {}) if op == "infer" else ValueError(reply)
        return reply

    for module in (access, admin):
        monkeypatch.setattr(module, "request", request)
    cloud["user"] = TOKEN
    return replies


# ---- A run that cannot use AI

@pytest.mark.parametrize("code", [
    "access_denied", "expired", "login_required", "token_ended", "pending_approval", "daily_limit", "budget_limit", "monthly_limit",
    "lifetime_limit", "quota_disabled", "paused", "service_unreachable", "service_error", "provider_not_configured", "a_new_answer"])
def test_a_refused_account_still_gets_its_code_fixed(engine, answers, capsys, code):
    answers["*"] = code
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    run = engine.start(project, "repair", "", True, False, background=False)
    assert run["status"] == "completed" and run["model"] == "local"
    assert [change["path"] for change in run["changes"]] == ["api/service.py"]
    assert run["notice"].startswith("AI was not used. ") and not re.search(r"[a-z]_[a-z]", run["notice"])
    assert "blocked" not in run["nodes"].values()
    cli.show_report(cli.Console(), run)
    assert "The free local check did the work." in " ".join(capsys.readouterr().out.split())


def test_a_refusal_in_the_middle_keeps_the_ai_results_and_the_free_fix(engine, answers):
    calls = []

    def infer(fields):
        calls.append(fields)
        return "access_denied" if len(calls) > 4 else {"content": "No verified issues.", "cost": .001, "tokens": 5}
    answers["infer"] = infer
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    run = engine.start(project, "repair", "", True, False, background=False)
    assert run["model"] == "hosted" and run["ai_notes"] and "notice" not in run
    assert run["status"] == "needs_review" and [change["path"] for change in run["changes"]] == ["api/service.py"]


@pytest.mark.parametrize("ended, words", [("token_ended", "does not work any more"), ("access_denied", "is blocked"),
                                          ("expired", "has expired"), ("login_required", "Sign in again")])
@pytest.mark.parametrize("before", [0, 3])
def test_access_that_ends_while_the_ai_works(engine, answers, ended, words, before):
    """Revoked, blocked, expired or disconnected in the middle: the open request is lost and the next one is refused."""
    calls = []

    def infer(fields):
        calls.append(fields)
        if len(calls) <= before:
            return {"content": "No verified issues.", "cost": .001, "tokens": 5}
        answers["me"] = ended
        return "unknown_ticket" if len(calls) == before + 1 else ended
    answers["infer"] = infer
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    run = engine.start(project, "repair", "", True, False, background=False)
    assert [change["path"] for change in run["changes"]] == ["api/service.py"]
    told = str([event["message"] for event in run["events"]])
    assert words in told and "stopped before it answered" not in told
    if before:
        assert run["model"] == "hosted" and run["ai_notes"]
    else:
        assert run["status"] == "completed" and run["notice"].startswith("AI could not finish. ") and run["sent"]


def test_a_lost_answer_of_a_good_account_is_not_called_a_refusal(engine, answers):
    answers["me"] = {"name": "sara", "used": 20, "quota": 20, "spent": .02, "budget": .3}  # This run was the last of the day.
    answers["infer"] = "unknown_ticket"
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    run = engine.start(project, "repair", "", True, False, background=False)
    told = str([event["message"] for event in run["events"]])
    assert "stopped before it answered" in told and "used all" not in told


@pytest.mark.parametrize("code, receipt, words", [
    ("daily_limit", {"quota": 0, "used": 0}, "This account has no AI runs."),
    ("budget_limit", {"budget": 0, "spent": 0}, "This account has no AI budget."),
    ("daily_limit", {"used": 20}, "New ones start at midnight"),
])
def test_a_limit_of_zero_does_not_promise_tomorrow(engine, answers, code, receipt, words):
    answers["infer"] = code
    answers["me"] = {"name": "sara", "used": 1, "quota": 20, "spent": .02, "budget": .3, **receipt}
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    assert words in engine.start(project, "repair", "", True, False, background=False)["notice"]


def test_a_removed_token_is_not_called_a_typing_mistake(monkeypatch, tmp_path):
    """The service answers a removed account and a mistyped token with the same code."""
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))

    class Refusing:
        def open(self, *args, **kwargs):
            raise HTTPError("", 403, "", {}, io.BytesIO(b'{"error": "invalid_token"}'))
    monkeypatch.setattr(access, "build_opener", lambda *args: Refusing())
    for op, code in (("login", "invalid_token"), ("me", "token_ended"), ("infer", "token_ended"), ("poll", "token_ended")):
        with pytest.raises(ValueError, match=f"^{code}$"):
            access.request(op, token=TOKEN)


def test_an_answer_that_cannot_be_used_leaves_the_free_fix(engine, answers):
    answers["infer"] = {"content": "Sorry, no.", "cost": .001, "tokens": 5}
    project = engine.store.add_project("Shop", "editor", {"main.py": BROKEN})["id"]
    run = engine.start(project, "repair", "", True, False, background=False)
    assert [change["path"] for change in run["changes"]] == ["main.py"]
    assert "the AI gave an answer that cannot be used" in run["quality"]["reasons"][0]
    assert "JSON" not in str(run["quality"]["reasons"])


def test_a_fix_says_what_it_leaves_in_the_code(engine, cloud):
    files = {"main.py": BROKEN, "app.js": "export const run = text => eval(text)\n"}
    project = engine.store.add_project("Shop", "editor", files)["id"]
    run = engine.start(project, "repair", "", False, False, background=False)
    assert quality.unfixed(run) == "1 serious problem is still in the code"
    client = TestClient(web_app(engine), base_url="http://127.0.0.1")
    assert client.get("/api/runs/" + run["id"]).json()["unfixed"] == quality.unfixed(run)


# ---- A window that closes during a run

def test_a_run_left_by_a_closed_window_is_not_active_forever(engine, cloud):
    project = engine.store.add_project("Shop", "editor", {"main.py": BROKEN})["id"]
    done = engine.start(project, "repair", "", False, False, background=False)
    left = {**done, "id": "abcdef012345", "status": "running", "finished": None}
    engine.store.save_run(left)
    other = Engine(state_directory(), seed=False)
    try:
        run = other.store.run(left["id"])
    finally:
        other.stop()
    assert run["status"] == "cancelled" and run["finished"]
    assert run["events"][-1]["message"].startswith("The app was closed before this analysis finished.")


def test_a_run_of_another_open_window_is_left_alone(engine, cloud):
    project = engine.store.add_project("Shop", "editor", {"main.py": BROKEN})["id"]
    done = engine.start(project, "repair", "", False, False, background=False)
    engine.store.save_run({**done, "id": "abcdef012345", "status": "running", "finished": None})
    engine.begin("abcdef012345")
    other = Engine(state_directory(), seed=False)
    try:
        assert other.store.run("abcdef012345")["status"] == "running"
    finally:
        other.stop()
        engine.release("abcdef012345")


def test_closing_the_app_stops_the_analysis(engine, answers):
    def slow(fields):
        time.sleep(.2)
        return {"content": "No verified issues.", "cost": .001, "tokens": 5}
    answers["infer"] = slow
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    run = engine.start(project, "repair", "", True, False)
    engine.stop()
    assert engine.store.run(run["id"])["status"] == "cancelled" and not engine.busy()


# ---- The short commands

@pytest.mark.parametrize("reply, words", [
    (None, ["sara", "active", "1 of 20 AI runs today"]),
    ("access_denied", ["blocked", "This account is blocked. Contact the operator."]),
    ("service_unreachable", ["not reachable", "Free local checks still work."]),
    ("token_ended", ["token not valid", "The account was removed, or it has a new token."]),
    ({"name": "sara", "used": 0, "quota": 3, "spent": 0, "budget": .3, "refusal": "monthly_limit"}, ["no runs left this month"]),
    ({"name": "sara", "used": 0, "quota": 3, "spent": 0, "budget": 0}, ["no budget", "Ask the operator to raise it."]),
    ({"name": "sara", "used": 0, "quota": 3, "spent": 0, "budget": .3, "refusal": ""}, ["active"]),
])
def test_status_says_whether_the_account_works(answers, capsys, reply, words):
    if reply:
        answers["*"] = reply
    assert cli.main(["status"]) == 0
    shown = " ".join(capsys.readouterr().out.split())
    assert all(word in shown for word in words) and "islam start" in shown


def test_status_says_that_ai_is_turned_off(engine, answers, capsys):
    cli.main(["status"])
    assert "AI agents ON" in " ".join(capsys.readouterr().out.split()).replace("│ ", "")
    account.remember(engine, ai=False)
    cli.main(["status"])
    shown = " ".join(capsys.readouterr().out.split()).replace("│ ", "")
    assert "AI agents OFF" in shown and "until you turn AI on" in shown


def test_the_open_console_follows_the_choices_of_another_window(engine, answers):
    async def drive():
        app = Terminal(engine, "http://127.0.0.1:9", None, motion=False)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(.3)
            assert app.account["ai"]
            account.remember(engine, ai=False)
            for _ in range(60):
                await pilot.pause(.05)
                if not app.account["ai"]:
                    break
            assert not app.account["ai"]
    asyncio.run(drive())


def test_sign_in_from_settings_comes_back_to_settings(engine, answers, cloud):
    from islam_space_orchestrator.terminal import ConsoleDialog
    from textual.widgets import Input
    cloud.clear()

    async def drive():
        app = Terminal(engine, "http://127.0.0.1:9", None, motion=False)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause(.3)
            await pilot.press("escape")
            await pilot.press("6")
            await pilot.pause(.2)
            next(b for b in app.screen.query(Button) if "Sign in" in str(b.label)).press()
            await pilot.pause(.3)
            app.screen.query_one(Input).value = TOKEN
            await pilot.press("enter")
            for _ in range(60):
                await pilot.pause(.05)
                if isinstance(app.screen, ConsoleDialog):
                    break
            assert isinstance(app.screen, ConsoleDialog) and app.screen.mode == "settings" and app.account["signed_in"]
    asyncio.run(drive())


def test_status_without_an_account(cloud, capsys):
    assert cli.main(["status"]) == 0
    assert "not signed in" in capsys.readouterr().out


def test_a_computer_without_a_password_store(engine, monkeypatch, capsys):
    """This is common on Linux servers."""
    def missing(*args):
        raise KeyringError("No recommended backend was available.")
    monkeypatch.setattr(access, "credential", CREDENTIAL)
    monkeypatch.setattr(access.keyring, "get_password", missing)
    cli.overall_status()
    shown = " ".join(capsys.readouterr().out.split())
    assert "not signed in" in shown and "This computer has no password store" in shown and "not reachable" not in shown
    assert not account.status(engine)["ai"]
    project = engine.store.add_project("Shop", "editor", {"main.py": BROKEN})["id"]
    assert engine.start(project, "repair", "", False, False, background=False)["status"] == "completed"


def test_start_opens_the_app_and_stop_closes_the_dashboard(cloud, monkeypatch, capsys):
    opened, halted = [], []
    monkeypatch.setattr(cli, "open_app", lambda **options: opened.append(options))
    assert cli.main(["start"]) == cli.main(["start", "shop", "--web"]) == 0
    assert opened == [{"web": False, "project_path": None, "no_motion": False}, {"web": True, "project_path": "shop", "no_motion": False}]
    assert cli.main(["stop"]) == 0 and "Nothing runs in the background" in capsys.readouterr().out
    monkeypatch.setattr(server, "probe", lambda *a: True)
    monkeypatch.setattr(server, "halt", lambda *a: halted.append(1))
    assert cli.main(["stop"]) == 0 and halted == [1]


def test_the_command_alone_outside_a_terminal_shows_the_commands(capsys):
    assert cli.main([]) == 0
    shown = capsys.readouterr().out
    assert "start" in shown and "status" in shown


def test_a_typing_mistake_suggests_the_command(capsys):
    assert cli.main(["statsu"]) == 2
    assert "Did you mean 'status'" in capsys.readouterr().err.replace('"', "'")


@pytest.mark.parametrize("command", [
    ["graph", "nope"], ["memory", "nope"], ["apply", "nope"], ["rollback", "nope"], ["report", "--run-id", "nope"],
    ["run", "--project", "nope"], ["plan", "nope", "faster"], ["workspace", "refresh", "nope"],
    ["workspace", "history", "nope"], ["workspace", "recover", "nope"], ["gate", "--run-id", "nope"],
])
def test_a_wrong_id_gets_a_sentence(engine, cloud, capsys, command):
    assert cli.main(["space", "orchestrator", *command]) != 0
    captured = capsys.readouterr()
    assert "Traceback" not in captured.err and "KeyError" not in captured.err
    assert "found" in captured.err + captured.out


# ---- Signing out and other accounts

def test_signing_out_inside_the_app(engine, answers, cloud):
    client = TestClient(web_app(engine), base_url="http://127.0.0.1")
    result = client.post("/api/session/sign-out", json={}).json()
    assert not result["signed_in"] and not result["ai"] and not cloud["user"]
    assert client.get("/api/session/usage").json() == {}


@pytest.mark.parametrize("code", ["access_denied", "token_ended", "expired", "login_required"])
def test_a_refused_token_can_always_be_removed(engine, answers, cloud, code):
    answers["*"] = code
    assert account.sign_out(engine) == "" and not cloud["user"]


def test_revoking_asks_first(answers, cloud, monkeypatch):
    cloud["admin"] = "iso_adm_" + "a" * 64
    calls = []
    monkeypatch.setattr(admin, "control", lambda op, **fields: calls.append(op) or {"users": []})
    monkeypatch.setattr(admin.sys.stdin, "isatty", lambda: True, raising=False)
    monkeypatch.setattr(admin.typer, "confirm", lambda *a, **k: (_ for _ in ()).throw(admin.typer.Abort()))
    assert cli.main(["admin", "revoke", "sara"]) != 0 and "revoke" not in calls


# ---- The console

def panel_text(app, selector):
    """The words that a person sees inside one panel, without its border."""
    area = app.query_one(selector).content_region
    lines = ["".join(part.text for part in strip) for strip in app.screen._compositor.render_strips()]
    return " ".join(" ".join(line[area.x:area.right] for line in lines[area.y:area.bottom]).split())


async def loaded(app, pilot):
    """The account is looked up beside the drawing, so wait until its answer is on the screen."""
    for _ in range(100):
        await pilot.pause(.05)
        if app.usage:
            break
    await pilot.pause(.2)


@pytest.mark.parametrize("size", [(157, 41), (120, 30), (100, 40), (80, 24)])
def test_the_first_screen_is_never_cut(engine, answers, size):
    answers["*"] = "access_denied"

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", None, motion=False)
        async with app.run_test(size=size) as pilot:
            await loaded(app, pilot)
            await pilot.press("m")  # The agents have nothing to say before the first run.
            await pilot.pause(.2)
            shown = " ".join(panel_text(app, f"#home-text-{step}") for step in ("project", "ai", "start"))
            for words in ("A folder, a ZIP or a Git link.", "This account is blocked. Contact the operator.",
                          "You review every change."):
                assert words in shown, words
            assert not app.query_one("#mesh-panel").display
            assert "AI BLOCKED" in panel_text(app, "#command")

    asyncio.run(exercise())


def test_a_refused_account_can_use_another_token_or_sign_out(engine, answers, cloud, shop):
    answers["*"] = "access_denied"
    project = Workspace(engine.store).link(str(shop))["project_id"]

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", project, motion=False)
        async with app.run_test(size=(120, 34)) as pilot:
            await loaded(app, pilot)
            await pilot.press("1")
            await pilot.pause(.2)
            assert "The free local check runs instead" in str(app.screen.query_one("#model-note", Static).render())
            assert str(app.screen.query_one("#sign-in", Button).label) == "Use another token"
            await pilot.press("escape")
            await pilot.press("6")
            await pilot.pause(.2)
            await pilot.click("#sign-out")
            await app.workers.wait_for_complete()
            await pilot.pause(.2)
            assert not cloud["user"] and not app.account["signed_in"]

    asyncio.run(exercise())


def test_closing_during_an_analysis_asks_once(engine, cloud, monkeypatch):
    monkeypatch.setattr(engine, "busy", lambda: True)

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", None, motion=False)
        closed = []
        monkeypatch.setattr(app, "exit", lambda *a: closed.append(1))
        async with app.run_test(size=(120, 34)) as pilot:
            await pilot.pause(.2)
            app.leave()
            await pilot.pause(.1)
            assert not closed and any("still running" in note.message for note in app._notifications)
            app.leave()
            assert closed

    asyncio.run(exercise())


@pytest.mark.parametrize("size", [(170, 48), (120, 32), (100, 30), (80, 24)])
@pytest.mark.parametrize("window", [lambda: SignInDialog(True), lambda: ConsoleDialog("settings"), DiskDialog, CodeEditor],
                         ids=["sign-in", "settings", "save", "code"])
def test_the_picture_behind_a_window_stays_in_place(engine, cloud, size, window):
    def lines(app):
        return ["".join(part.text for part in strip) for strip in app.screen._compositor.render_strips()]

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:1", None, motion=False)
        async with app.run_test(size=size) as pilot:
            await pilot.pause(.3)
            before = lines(app)
            await app.push_screen(window())
            await pilot.pause(.3)
            area = app.screen.query("#dialog, #code-dialog").first().region
            after = lines(app)
            assert area.width < size[0] and len(after) == len(before) == size[1]
            for row, (old, new) in enumerate(zip(before, after)):
                if area.y <= row < area.bottom:
                    old, new = old[:area.x] + old[area.right:], new[:area.x] + new[area.right:]
                assert new == old, row

    asyncio.run(exercise())


# ---- The web page

def test_the_page_knows_which_files_are_checked(engine):
    checked = TestClient(web_app(engine), base_url="http://127.0.0.1").get("/api/overview").json()["checked"]
    assert ".py" in checked and ".md" not in checked


# ---- Everything around the app can break

ME = {"name": "sara", "used": 1, "quota": 20, "spent": .02, "budget": .3, "enabled": True, "configured": True}


class Service:
    """Answers like the real service, one step below access.request."""

    def __init__(self, answer):
        self.answer = answer

    def open(self, request, timeout=0):
        if isinstance(self.answer, Exception):
            raise self.answer
        return io.BytesIO(self.answer)


@pytest.fixture
def service(monkeypatch, tmp_path, cloud):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(access.time, "sleep", lambda seconds: None)
    cloud["user"] = TOKEN
    for module in (access, admin):
        monkeypatch.setattr(module, "request", REQUEST)

    def choose(answer):
        monkeypatch.setattr(access, "build_opener", lambda *args: Service(answer))
        return account
    return choose


@pytest.mark.parametrize("answer", [
    b"", b"<html>Sign in to the hotel Wi-Fi</html>", b"[]", b'"text"', b"null", b"7", b"{}", b"\xff\xfe", b"[" * 100_000,
    json.dumps({**ME, "quota": None}).encode(), json.dumps({**ME, "used": "x"}).encode(), json.dumps({**ME, "name": 5}).encode(),
    URLError(OSError("getaddrinfo failed")), TimeoutError(), ConnectionResetError(), IncompleteRead(b""),
    HTTPError("", 500, "", {}, io.BytesIO(b"<html>")), HTTPError("", 429, "", {}, io.BytesIO(b"")),
    HTTPError("", 403, "", {}, io.BytesIO(b'{"error": {"a": 1}}')), HTTPError("", 302, "", {}, io.BytesIO(b"[]"))])
def test_a_broken_connection_or_service_is_only_a_sentence(service, capsys, answer):
    now = service(answer).look()
    assert now["state"] in {"Not reachable", "Not working"} and now["error"][0].isupper() and not now["sign_in"]
    for command in (["status"], ["space", "orchestrator", "usage"], ["admin"], ["logout"]):
        assert cli.main(command) in (0, 1)
        told = capsys.readouterr()
        assert "Traceback" not in told.err + told.out and not re.search(r"[a-z]_[a-z]+_?[a-z]*:", told.err)


def test_a_wait_without_internet_ends(service):
    service(URLError(OSError("offline")))
    with pytest.raises(access.InferenceError, match="worker_interrupted"):
        access.wait_for_result({"pending": "a" * 36}, TOKEN, lambda: None)


def test_every_answer_of_the_service_has_a_sentence():
    codes = """post_only invalid_token too_large empty invalid_ticket response_unavailable invalid_task provider_not_configured
        invalid_batch upstream_http_500 upstream_http_429 upstream_unavailable unknown_cost unexpected_response_source response_truncated
        empty_response output_withheld unknown_action invalid_name invalid_limit invalid_expiry invalid_session invalid_data
        gateway_unavailable access_denied pending_approval unknown_hold user_required expired device_required device_limit login_required
        paused duplicate_stage job_expired monthly_limit lifetime_limit quota_disabled daily_limit budget_limit busy invalid_retry
        admin_required protected_admin name_taken unknown_user timezone_required session_missing unknown_ticket worker_interrupted
        worker_limit poll_unavailable service_unreachable service_error token_ended no_password_store no_budget folder_locked"""
    for code in codes.split():
        told = explain(ValueError(code))
        assert told[0].isupper() and told.endswith(".") and not re.search(r"\w_\w", told.replace("ISLAM_", "")), code
    assert explain(ValueError("a_new_answer")) == "The AI service refused this: a new answer. Update the app, then try again."


@pytest.mark.parametrize("damage", ["garbage", "middle", "empty"])
def test_damaged_saved_data_is_kept_and_the_app_starts_again(tmp_path, damage):
    first = Engine(tmp_path, seed=False)
    first.store.add_project("Sample", "editor", {f"m{number}.py": "x = 1\n" * 900 for number in range(9)})
    first.stop()
    file = tmp_path / "workspace.sqlite3"
    for part in tmp_path.glob("workspace.sqlite3-*"):
        part.unlink()
    whole = file.read_bytes()
    file.write_bytes({"garbage": b"garbage" * 999, "middle": whole[:4096] + b"\xff" * 8192 + whole[12288:], "empty": b""}[damage])
    again = Engine(tmp_path, seed=False)
    assert again.overview()["projects"] == []
    kept = list(tmp_path.glob("workspace-damaged-*.sqlite3"))
    assert len(kept) == (damage != "empty") and bool(again.store.warning) == (damage != "empty")
    again.store.add_project("New", "editor", EXAMPLE)
    again.stop()
    assert not Engine(tmp_path, seed=False).store.warning


def test_a_locked_or_full_workspace_is_not_called_damaged(tmp_path, monkeypatch):
    Engine(tmp_path, seed=False).stop()
    monkeypatch.setattr(Store, "prepare", lambda self: (_ for _ in ()).throw(sqlite3.OperationalError("database or disk is full")))
    with pytest.raises(sqlite3.OperationalError) as problem:
        Store(tmp_path)
    assert explain(problem.value) == "The disk is full." and (tmp_path / "workspace.sqlite3").exists()
    assert not list(tmp_path.glob("workspace-damaged-*"))


@pytest.mark.parametrize("name, content", [
    (".active-profile", b""), (".active-profile", b"\xff\xfe"), (".active-profile", b"../../x"), ("choices.json", b"[1"),
    ("choices.json", b"\xff"), ("choices.json", b"[]"), ("server.json", b"{"), ("server.json", b"[]"), ("server.json", b"\xff"),
    ("server.json", b'{"port": "x", "instance": "y"}'), (".device", b""), (".device", b"zz"), ("server.log", b"\xff\xfe\x00")])
def test_a_damaged_small_file_never_stops_the_app(tmp_path, monkeypatch, capsys, cloud, name, content):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    (tmp_path / name).write_bytes(content)
    for command in (["status"], ["server", "logs"], ["space", "orchestrator", "projects"], ["stop"]):
        assert cli.main(command) == 0, capsys.readouterr()
    assert re.fullmatch("[0-9a-f]{32}", access.this_device())


def test_a_disk_that_fills_up_during_a_run_leaves_the_app_free(engine, monkeypatch):
    project, saves, real = engine.store.add_project("Sample", "editor", EXAMPLE)["id"], [], Store.save_run

    def save(self, run):
        saves.append(run["status"])
        if len(saves) > 6:
            raise sqlite3.OperationalError("database or disk is full")
        return real(self, run)
    monkeypatch.setattr(Store, "save_run", save)
    with pytest.raises(sqlite3.OperationalError):
        engine.start(project, "repair", "", False, False, background=False)
    monkeypatch.setattr(Store, "save_run", real)
    assert not engine.busy() and engine.overview()["runs"][0]["status"] == "cancelled"
    assert engine.start(project, "repair", "", False, False, background=False)["status"] == "completed"


def test_open_windows_follow_an_account_that_was_changed_elsewhere(tmp_path, monkeypatch, answers):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    answers["*"] = ME
    one, other = Engine(state_directory(), seed=False), Engine(state_directory(), seed=False)
    old = other.store.add_project("Old", "editor", EXAMPLE)["id"]
    page = TestClient(web_app(other), base_url="http://127.0.0.1:8765")
    admin.authenticate(TOKEN)
    changed = page.get("/api/overview")
    assert changed.status_code == 409 and changed.json()["reload"]
    assert old not in str(page.get("/api/overview").json()["projects"]) and other.profile_root == tmp_path / "profiles" / "sara"
    assert page.post("/api/runs", json={"project_id": old}).status_code == 404
    # An analysis that is running keeps its account until it ends.
    mine = other.store.add_project("Mine", "editor", EXAMPLE)["id"]
    cancel = other.begin("a" * 12)
    admin.forget()
    assert page.get("/api/overview").status_code == 200 and not cancel.is_set()
    refused = page.post("/api/runs", json={"project_id": mine})
    assert refused.status_code == 409 and "Wait for the current analysis to finish" in refused.json()["detail"]
    other.release("a" * 12)
    assert page.get("/api/overview").status_code == 409
    assert old in str(page.get("/api/overview").json()["projects"])
    one.stop(), other.stop()


def test_the_dashboard_is_found_whichever_account_is_signed_in(tmp_path, monkeypatch):
    from islam_space_orchestrator import server
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    running = {"port": 9000, "instance": "new"}
    monkeypatch.setattr(server, "probe", lambda cfg, stop=False: bool(cfg))
    (tmp_path / "server.json").write_text(json.dumps(running))
    (tmp_path / ".active-profile").write_text("sara")
    assert server.current() == running
    # Version 0.7.3 kept this file with the account.
    old = tmp_path / "profiles" / "sara"
    old.mkdir(parents=True)
    (tmp_path / "server.json").replace(old / "server.json")
    assert server.current() == running


@pytest.mark.parametrize("text", ["\ud800", "a\x00b", "x" * 5000, "../../x", "C:\\"])
def test_strange_text_gets_a_clear_answer(engine, text):
    page = TestClient(web_app(engine), base_url="http://127.0.0.1:8765", raise_server_exceptions=False)
    project = engine.store.add_project("Sample", "editor", EXAMPLE)["id"]
    for path, sent in (("/api/runs", {"project_id": text}), ("/api/runs", {"project_id": project, "workflow": text}),
                       (f"/api/projects/{project}/plan", {"goal": text}), ("/api/projects", {"source": "editor", "files": {text: "x"}})):
        answer = page.post(path, content=json.dumps(sent), headers={"content-type": "application/json"})
        assert answer.status_code < 500 and "codec" not in answer.text and "surrogate" not in answer.text


def test_code_that_no_check_can_read_never_gets_a_silent_good_grade(engine, answers, capsys):
    """Java has no syntax check here, so 100 points alone would promise too much."""
    broken = "class A { int f(int[] p) { return p[p.length]\n } }\n"
    answers["infer"] = lambda fields: {"cost": .001, "tokens": 5, "content": json.dumps(
        {"files": {"A.java": broken.replace("p[p.length]", "p[p.length - 1];")}}) if fields["stage"] == "repair" else "No verified issues."}
    project = engine.store.add_project("Java", "editor", {"A.java": broken})["id"]
    run = engine.start(project, "repair", "", True, False, background=False)
    assert run["changes"] and not run["quality"]["passed"] and quality.unread(run) in run["quality"]["reasons"]
    assert "Python, JavaScript, TypeScript and JSON" in str(run["checks"]["after"])
    assert "found no problem before or after" not in str(quality.verdict(run)) and quality.unread(run) in str(quality.verdict(run))
    page = TestClient(web_app(engine), base_url="http://127.0.0.1:8765")
    assert page.get("/api/runs/" + run["id"]).json()["unread"] == quality.unread(run)
    cli.show_report(cli.Console(), run)
    assert "read it yourself before you use it" in " ".join(capsys.readouterr().out.split())
    python = engine.start(engine.store.add_project("Python", "editor", EXAMPLE)["id"], "repair", "", False, False, background=False)
    assert not quality.unread(python)
