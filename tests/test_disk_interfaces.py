"""CLI, web and terminal reach the same disk service and the same guards."""

import asyncio
import hashlib
import re
import subprocess
import threading

import pytest
from starlette.testclient import TestClient
from typer.testing import CliRunner

from islam_space_orchestrator import environments, workspace_cli
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.cli import app as cli_app
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.terminal import Terminal
from islam_space_orchestrator.terminal_disk import DiskDialog
from islam_space_orchestrator.workspace import Workspace, filesystem


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(workspace_cli, "interactive", lambda: True)
    root = (tmp_path / "shop").resolve()
    root.mkdir()
    (root / "invoice.py").write_text("def total(items)\n    return sum(items)\n")
    return root


def invoke(*args, text=""):
    return CliRunner().invoke(cli_app, ["space", "orchestrator", *args], input=text)


def test_cli_link_preview_cancel_apply_and_rollback(home):
    before = digest(home / "invoice.py")
    linked = invoke("workspace", "link", str(home), text="y\n")
    assert linked.exit_code == 0, linked.output
    pid = re.search(r"Project ID (\w+)", linked.output).group(1)
    assert invoke("run", "--project", pid).exit_code == 0
    from islam_space_orchestrator.store import state_directory
    worker = Engine(state_directory(), seed=False)
    run_id = worker.overview()["runs"][0]["id"]
    worker.executor.shutdown()
    shown = invoke("workspace", "preview", run_id)
    assert shown.exit_code == 0, shown.output
    preview = re.search(r"--preview (\w{12})", shown.output).group(1)
    assert digest(home / "invoice.py") == before
    cancelled = invoke("workspace", "apply", run_id, "--preview", preview, text="\n")
    assert cancelled.exit_code == workspace_cli.EXIT_DENIED
    assert digest(home / "invoice.py") == before
    applied = invoke("workspace", "apply", run_id, "--preview", preview, text="Write 1 file to shop\n")
    assert applied.exit_code == 0, applied.output
    assert (home / "invoice.py").read_text().startswith("def total(items):")
    tx = re.search(r"transaction (\w{12})", applied.output).group(1)
    assert tx in invoke("workspace", "history", pid).output
    dry = invoke("workspace", "rollback", tx, "--dry-run")
    back = re.search(r"--preview (\w{12})", dry.output).group(1)
    done = invoke("workspace", "rollback", tx, "--preview", back, text="Restore 1 file in shop\n")
    assert done.exit_code == 0, done.output
    assert digest(home / "invoice.py") == before


def test_cli_refuses_noninteractive_writes_and_reports_exit_codes(home, monkeypatch):
    monkeypatch.setattr(workspace_cli, "interactive", lambda: False)
    assert invoke("workspace", "link", str(home)).exit_code == workspace_cli.EXIT_DENIED
    assert invoke("workspace", "status", "missing").exit_code == workspace_cli.EXIT_INVALID
    assert invoke("create", "x", "--folder", str(home)).exit_code == workspace_cli.EXIT_DENIED


def test_cli_create_plans_approves_verifies_then_writes(home, monkeypatch):
    """Three decisions: send the planning request, approve the plan, type the disk confirmation."""
    import json
    from islam_space_orchestrator import access, runners
    from test_disk_workspace import fake_verify

    (home / "invoice.py").write_text("def total(items):\n    return sum(items)\n")
    answers = {
        "planner": {"agents": ["review", "repair", "tests", "judge"], "focus": ["invoice.py"],
                    "outputs": ["tests/test_invoice.py"], "reason": "Add tax", "criteria": "Tax is applied"},
        "implement": {"files": {"invoice.py": "def total(items):\n    return sum(items)\n\n\n"
                                              "def with_tax(items):\n    return total(items) * 1.2\n"}},
        "tests": {"files": {"tests/test_invoice.py": "import unittest\nfrom invoice import with_tax\n\n\n"
                                                     "class T(unittest.TestCase):\n    def test_tax(self):\n"
                                                     "        self.assertEqual(with_tax([10]), 12)\n"}}}
    monkeypatch.setattr(access, "credential", lambda: "test")
    monkeypatch.setattr(access, "request", lambda op, **kw: {"content": json.dumps(answers.get(kw["stage"], "OK")),
                                                             "cost": 0.0, "tokens": 0})
    monkeypatch.setattr(runners, "verify", fake_verify)
    monkeypatch.setattr(environments, "docker", lambda: False)
    cancelled = invoke("create", "add tax", "--folder", str(home), "--model", text="y\ny\ny\n\n")
    assert cancelled.exit_code == workspace_cli.EXIT_DENIED, cancelled.output
    assert not (home / "tests").exists()
    done = invoke("create", "add tax", "--folder", str(home), "--model", text="y\ny\nWrite 2 files to shop\n")
    assert done.exit_code == 0, done.output
    assert "def with_tax" in (home / "invoice.py").read_text()
    assert (home / "tests" / "test_invoice.py").exists()


def test_cli_create_requires_explicit_model_permission(home):
    result = invoke("create", "add an invoice", "--folder", str(home))
    assert result.exit_code == workspace_cli.EXIT_INVALID
    assert "--model" in result.output


@pytest.fixture
def served(tmp_path, monkeypatch, home):
    engine = Engine(tmp_path / "state", seed=False)
    space = Workspace(engine.store)
    pid = space.link(str(home))["project_id"]
    run = engine.start(pid, "repair", "", False, False, background=False)
    yield engine, space, pid, run
    engine.executor.shutdown()


ORIGIN = {"origin": "http://testserver"}


def test_web_requires_pairing_origin_and_exact_confirmation(served, home):
    engine, space, pid, run = served
    client = TestClient(web_app(engine))
    before = digest(home / "invoice.py")
    assert client.get(f"/api/workspace/projects/{pid}").json()["state"] == "linked"
    assert client.post("/api/workspace/previews", json={"run_id": run["id"]}, headers=ORIGIN).status_code == 403
    assert client.post("/api/workspace/session", json={"code": "AAAAA-BBBBB"}, headers=ORIGIN).status_code == 403
    code = space.pairing_code()
    assert client.post("/api/workspace/session", json={"code": code}).status_code == 403  # no origin, not consumed
    session = client.post("/api/workspace/session", json={"code": code}, headers=ORIGIN).json()["token"]
    headers = {**ORIGIN, "x-disk-session": session}
    assert client.post("/api/workspace/session", json={"code": code}, headers=ORIGIN).status_code == 403  # single use
    assert client.post("/api/workspace/previews", json={"run_id": run["id"]},
                       headers={"x-disk-session": session, "origin": "http://evil.test"}).status_code == 403
    assert client.post("/api/workspace/previews", json={"run_id": run["id"], "root": "C:/"},
                       headers=headers).status_code == 422
    preview = client.post("/api/workspace/previews", json={"run_id": run["id"]}, headers=headers).json()
    assert preview["eligible"] and digest(home / "invoice.py") == before
    wrong = client.post("/api/workspace/commits", json={"preview_id": preview["id"], "confirm": "yes"}, headers=headers)
    assert wrong.status_code == 400 and digest(home / "invoice.py") == before
    done = client.post("/api/workspace/commits", json={"preview_id": preview["id"], "confirm": preview["confirmation"]},
                       headers=headers)
    assert done.status_code == 200 and done.json()["status"] == "committed"
    assert (home / "invoice.py").read_text().startswith("def total(items):")
    again = client.post("/api/workspace/commits", json={"preview_id": preview["id"], "confirm": preview["confirmation"]},
                        headers=headers)
    assert again.json()["id"] == done.json()["id"]
    assert client.post(f"/api/runs/{run['id']}/apply").status_code == 409  # snapshot moved on; still no disk write
    back = client.post("/api/workspace/rollback-previews", json={"transaction_id": done.json()["id"]}, headers=headers).json()
    client.post("/api/workspace/rollbacks", json={"preview_id": back["id"], "confirm": back["confirmation"]}, headers=headers)
    assert digest(home / "invoice.py") == before
    assert client.post("/api/workspace/session/end", json={}, headers=headers).status_code == 200
    assert client.post("/api/workspace/previews", json={"run_id": run["id"]}, headers=headers).status_code == 403


def test_container_dashboard_cannot_write(served, home):
    engine, space, pid, run = served
    client = TestClient(web_app(engine, container=True))
    assert client.get(f"/api/workspace/projects/{pid}").json()["eligible"] is False
    code = space.pairing_code()
    assert client.post("/api/workspace/session", json={"code": code}, headers=ORIGIN).status_code == 403


def test_old_snapshot_routes_never_write(served, home):
    engine, space, pid, run = served
    client = TestClient(web_app(engine))
    before = digest(home / "invoice.py")
    assert client.post(f"/api/runs/{run['id']}/apply").status_code == 200
    assert client.post(f"/api/runs/{run['id']}/rollback").status_code == 200
    assert digest(home / "invoice.py") == before


def test_terminal_disk_dialog_previews_then_writes(served, home):
    engine, space, pid, run = served

    async def exercise():
        app = Terminal(engine, "http://127.0.0.1:8765", pid, motion=False)
        app.run_id = run["id"]
        async with app.run_test(size=(146, 43)) as pilot:
            await pilot.pause()
            await pilot.press("8")
            await pilot.pause()
            dialog = app.screen
            assert isinstance(dialog, DiskDialog)
            assert app.focused.id == "disk-cancel"
            await pilot.click("#disk-preview")
            await pilot.pause(0.5)
            for _ in range(40):
                if dialog.preview:
                    break
                await pilot.pause(0.1)
            assert dialog.preview and str(dialog.query_one("#disk-write").label) == "Write 1 file to shop"
            assert (home / "invoice.py").read_text().startswith("def total(items)\n")
            await pilot.click("#disk-write")
            for _ in range(40):
                if (home / "invoice.py").read_text().startswith("def total(items):"):
                    break
                await pilot.pause(0.1)
            assert (home / "invoice.py").read_text().startswith("def total(items):")
            await pilot.press("escape")

    asyncio.run(exercise())


def test_a_file_that_another_program_reads_is_saved_a_moment_later(served, home):
    """Windows refuses to replace a file that an editor or an antivirus has open. That is usually over in a moment."""
    engine, space, pid, run = served
    preview = space.preview(run["id"])
    reader = (home / "invoice.py").open()
    timer = threading.Timer(.7, reader.close)
    timer.start()
    assert space.commit(preview["id"], preview["confirmation"])["status"] == "committed"
    timer.join()
    assert (home / "invoice.py").read_text().startswith("def total(items):")
    undo = space.rollback_preview(space.status(pid)["transactions"][0]["id"])
    reader = (home / "invoice.py").open()
    timer = threading.Timer(.7, reader.close)
    timer.start()
    assert space.rollback(undo["id"], undo["confirmation"])["status"] == "committed"
    timer.join()
    assert (home / "invoice.py").read_text().startswith("def total(items)\n")


def test_a_file_that_stays_open_or_changes_while_waiting_is_never_overwritten(tmp_path, monkeypatch):
    target = tmp_path / "a.py"
    target.write_bytes(b"old")
    monkeypatch.setattr(filesystem, "PATIENCE", .3)
    monkeypatch.setattr(filesystem, "WINDOWS", True)

    def busy(source, destination):
        raise PermissionError(13, "in use", str(destination))
    monkeypatch.setattr(filesystem.os, "replace", busy)
    with pytest.raises(OSError, match="a.py is open in another program"):
        filesystem.replace(target, b"new", None)

    def edited(source, destination):
        target.write_bytes(b"typed by a person")
        raise PermissionError(13, "in use", str(destination))
    monkeypatch.setattr(filesystem.os, "replace", edited)
    with pytest.raises(OSError, match="changed on disk"):
        filesystem.replace(target, b"new", None)
    assert target.read_bytes() == b"typed by a person" and [p.name for p in tmp_path.iterdir()] == ["a.py"]


def test_environment_requirements_are_strict():
    assert environments.requirements({"requirements.txt": "Django==5.1\nrequests>=2,<3  # http\n\n"}) == [
        "Django==5.1", "requests>=2,<3"]
    for line in ("git+https://x/y.git", "-r other.txt", "--index-url https://evil", "./local", "pkg @ https://x"):
        with pytest.raises(ValueError):
            environments.requirements({"requirements.txt": line})
    assert environments.tag(["a==1"]) == environments.tag(["a==1"]) != environments.tag(["a==2"])


def test_environment_build_uses_docker_only_after_approval(monkeypatch):
    calls = []
    monkeypatch.setattr(environments, "docker", lambda: True)
    monkeypatch.setattr(environments.shutil, "which", lambda name: "docker")

    def run(args, **kwargs):
        calls.append((args, kwargs.get("input")))
        return subprocess.CompletedProcess(args, 0, b"", b"")

    monkeypatch.setattr(environments.subprocess, "run", run)
    info = environments.build({"requirements.txt": "Django==5.1\n"})
    build = next(item for item in calls if item[0][:2] == ["docker", "build"])
    assert b'pip install "Django==5.1"' in build[1]
    assert info["ready"] and info["image"].startswith("islam-env:")
    from islam_space_orchestrator.runners import available_checks
    files = {"requirements.txt": "Django==5.1\n", "tests/test_app.py": "import django\n"}
    assert available_checks(files)[0][1] == info["image"]


def test_monorepo_requirements_add_pytest_and_secrets_stay_out(tmp_path):
    from islam_space_orchestrator.sources import allowed, folder_files, test_file
    files = {"app/requirements.txt": "sympy\n", "api/requirements.txt": "fastapi==0.115.0\n",
             "app/tests/test_x.py": "import pytest\n"}
    assert environments.requirements(files) == ["fastapi==0.115.0", "pytest", "sympy"]
    assert test_file("maths_ai_agent/tests/test_tier.py") and test_file("tests/test_a.py")
    assert not test_file("maths_ai_agent/test_tier.py") and not test_file("tests/helper.py")
    for name in ("token.json", "client_secret_123.apps.googleusercontent.com.json", "credentials.json",
                 "my-service-account.json", "token.backup.2026.json"):
        assert not allowed(name)
    (tmp_path / "token.json").write_text("{}")
    (tmp_path / "a.py").write_text("x = 1\n")
    assert list(folder_files(str(tmp_path))[1]) == ["a.py"]
