"""Direct workspace editing: every assertion reads the real filesystem, not status text."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading

import pytest

from islam_space_orchestrator import access, runners
from islam_space_orchestrator.analysis import syntax_checks
from islam_space_orchestrator.decisions import remember
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.missions import transact
from islam_space_orchestrator.store import Conflict
from islam_space_orchestrator.workspace import Workspace
from islam_space_orchestrator.workspace import service as disk
from islam_space_orchestrator.workspace.policy import validate_root, writable


def fake_verify(files, include_tests):
    """Syntax checks plus a passing isolated suite when one exists. No Docker needed."""
    checks = [{"name": item["path"], "status": "passed" if item["passed"] else "failed", "output": item["message"]}
              for item in syntax_checks(files)]
    checks += [{"name": name, "status": "passed", "output": "Ran 1 test\nOK"}
               for name, _, _ in runners.available_checks(files)]
    return checks


def hashes(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    worker = Engine(tmp_path / "state", seed=False)
    yield worker
    worker.executor.shutdown(wait=True)


@pytest.fixture
def folder(tmp_path):
    root = (tmp_path / "My Shop").resolve()
    (root / ".git").mkdir(parents=True)
    (root / ".git" / "index").write_bytes(b"staged-index")
    (root / "shipping.py").write_bytes(b"\xef\xbb\xbfdef cost(weight)\r\n    return weight * 2\r\n")
    (root / "notes.md").write_bytes(b"draft notes, not saved anywhere else\n")
    return root


@pytest.fixture
def space(engine):
    return Workspace(engine.store, verifier=fake_verify)


def repair(engine, pid):
    return engine.start(pid, "repair", "", False, False, background=False)


def test_link_reads_only_and_legacy_projects_stay_detached(engine, space, folder):
    before = hashes(folder)
    legacy = engine.store.add_project("Old", "local", {"a.py": "x = 1\n"}, str(folder))
    status = space.link(str(folder))
    assert status["state"] == "linked" and status["name"] == "My Shop"
    assert space.status(legacy["id"])["state"] == "snapshot_only"
    assert hashes(folder) == before
    project = engine.store.project(status["project_id"])
    assert project["source"] == "linked" and str(folder) not in json.dumps(project)
    assert project["files"]["shipping.py"] == "def cost(weight)\n    return weight * 2\n"


def test_snapshot_apply_and_rollback_never_touch_disk(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    before = hashes(folder)
    run = repair(engine, pid)
    engine.store.apply(run["id"])
    engine.store.rollback(run["id"])
    assert hashes(folder) == before


def test_preview_commit_and_byte_exact_rollback(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    original = hashes(folder)
    run = repair(engine, pid)
    assert run["status"] == "completed" and run["changes"]
    preview = space.preview(run["id"])
    assert hashes(folder) == original
    assert preview["eligible"] and preview["operations"][0]["kind"] == "modify"
    with pytest.raises(disk.Denied):
        space.commit(preview["id"], "yes")
    tx = space.commit(preview["id"], preview["confirmation"])
    assert tx["status"] == "committed"
    data = (folder / "shipping.py").read_bytes()
    assert data == b"\xef\xbb\xbfdef cost(weight):\r\n    return weight * 2\r\n"
    assert space.commit(preview["id"], preview["confirmation"])["id"] == tx["id"]
    assert engine.store.project(pid)["files"]["shipping.py"].startswith("def cost(weight):")
    assert space.status(pid)["state"] == "linked"
    back = space.rollback_preview(tx["id"])
    assert hashes(folder) != original
    done = space.rollback(back["id"], back["confirmation"])
    assert done["status"] == "committed"
    assert hashes(folder) == original
    assert space.status(pid)["state"] == "linked"
    with pytest.raises(Conflict):
        space.rollback_preview(tx["id"])


def test_external_edit_after_preview_blocks_the_write(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    preview = space.preview(repair(engine, pid)["id"])
    (folder / "shipping.py").write_bytes(b"def cost(weight): return 0\n")
    edited = hashes(folder)
    with pytest.raises(Conflict):
        space.commit(preview["id"], preview["confirmation"])
    assert hashes(folder) == edited


def test_later_user_edit_blocks_rollback(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    preview = space.preview(repair(engine, pid)["id"])
    tx = space.commit(preview["id"], preview["confirmation"])
    (folder / "shipping.py").write_text("def cost(weight):\n    return 1\n")
    edited = hashes(folder)
    with pytest.raises(Conflict):
        space.rollback_preview(tx["id"])
    assert hashes(folder) == edited


def test_protected_rule_added_after_preview_denies_write(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    preview = space.preview(repair(engine, pid)["id"])
    remember(engine.store, pid, "add", "shipping.py", kind="protect")
    before = hashes(folder)
    with pytest.raises(Conflict):
        space.commit(preview["id"], preview["confirmation"])
    assert hashes(folder) == before


def test_expired_preview_is_refused(engine, space, folder, monkeypatch):
    pid = space.link(str(folder))["project_id"]
    monkeypatch.setattr(disk, "PREVIEW_SECONDS", -1)
    preview = space.preview(repair(engine, pid)["id"])
    with pytest.raises(Conflict):
        space.commit(preview["id"], preview["confirmation"])


def test_failed_verification_writes_nothing(engine, folder):
    original = (folder / "shipping.py").read_text(encoding="utf-8-sig")
    space = Workspace(engine.store, verifier=lambda files, tests: [
        {"name": "Python tests", "status": "passed" if files["shipping.py"] == original else "failed", "output": "1 failed"}])
    (folder / "tests").mkdir()
    (folder / "tests" / "test_shipping.py").write_text("import unittest\n")
    pid = space.link(str(folder))["project_id"]
    before = hashes(folder)
    preview = space.preview(repair(engine, pid)["id"])
    assert not preview["eligible"] and preview["blockers"]
    with pytest.raises(disk.VerificationFailed):
        space.commit(preview["id"], preview["confirmation"])
    assert hashes(folder) == before


@pytest.mark.parametrize("point", ["prepared", "writing", "written:0", "verifying"])
def test_crash_at_each_transition_is_recovered(engine, space, folder, point):
    pid = space.link(str(folder))["project_id"]
    original = hashes(folder)
    preview = space.preview(repair(engine, pid)["id"])

    def crash(where):
        if where == point:
            raise disk.Crash()

    space.fault = crash
    with pytest.raises(disk.Crash):
        space.commit(preview["id"], preview["confirmation"])
    restarted = Workspace(engine.store, verifier=fake_verify)
    assert restarted.status(pid)["state"] == "recovery_required"
    with pytest.raises(disk.RecoveryRequired):
        restarted.preview(repair(engine, pid)["id"])
    report = restarted.recover(pid)
    assert report["recovered"][0]["status"] == "restored"
    assert hashes(folder) == original
    assert restarted.status(pid)["state"] == "linked"


def test_failure_mid_write_restores_every_file(engine, space, folder, monkeypatch):
    (folder / "pricing.py").write_text("def price(x)\n    return x\n")
    pid = space.link(str(folder))["project_id"]
    original = hashes(folder)
    preview = space.preview(repair(engine, pid)["id"])
    assert len(preview["operations"]) == 2
    real = disk.fs.replace
    calls = []

    def flaky(target, data, mode):
        calls.append(target)
        if len(calls) == 2:
            raise PermissionError("file is locked by another program")
        real(target, data, mode)

    monkeypatch.setattr(disk.fs, "replace", flaky)
    with pytest.raises(Conflict, match="restored"):
        space.commit(preview["id"], preview["confirmation"])
    assert hashes(folder) == original
    assert space.history(pid)[0]["status"] == "restored"


def test_third_party_value_during_recovery_is_preserved(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    preview = space.preview(repair(engine, pid)["id"])
    space.fault = lambda where: (_ for _ in ()).throw(disk.Crash()) if where == "verifying" else None
    with pytest.raises(disk.Crash):
        space.commit(preview["id"], preview["confirmation"])
    (folder / "shipping.py").write_text("someone else\n")
    report = Workspace(engine.store).recover(pid)
    assert report["recovered"][0]["status"] == "recovery_required"
    assert (folder / "shipping.py").read_text() == "someone else\n"
    resolved = Workspace(engine.store).recover(pid, resolve=True)
    assert resolved["recovered"][0]["status"] == "resolved_manually"


def test_double_submit_from_two_threads_writes_once(engine, space, folder):
    pid = space.link(str(folder))["project_id"]
    preview = space.preview(repair(engine, pid)["id"])
    results, errors = [], []

    def submit():
        try:
            results.append(Workspace(engine.store).commit(preview["id"], preview["confirmation"])["id"])
        except Conflict as error:
            errors.append(error)

    threads = [threading.Thread(target=submit) for _ in range(3)]
    for item in threads:
        item.start()
    for item in threads:
        item.join()
    assert len(set(results)) == 1
    assert len(space.history(pid)) == 1
    assert engine.store.project(pid)["version"] == 2


def test_snapshot_sources_cannot_write(engine, space):
    for source in ("archive", "repository", "editor", "upload", "local", "example"):
        project = engine.store.add_project("S", source, {"a.py": "def f()\n    return 1\n"})
        run = repair(engine, project["id"])
        with pytest.raises(ValueError, match="snapshot only"):
            space.preview(run["id"])


def test_disabled_feature_refuses_new_writes(engine, space, folder, monkeypatch):
    pid = space.link(str(folder))["project_id"]
    monkeypatch.setenv("ISLAM_DISABLE_DISK_WRITES", "1")
    with pytest.raises(ValueError, match="disabled"):
        space.preview(repair(engine, pid)["id"])


def test_root_validation(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    with pytest.raises(ValueError):
        validate_root(str(Path.home()))
    with pytest.raises(ValueError):
        validate_root(Path.home().anchor)
    with pytest.raises(ValueError):
        validate_root("relative/folder")
    with pytest.raises(ValueError):
        validate_root(r"\\server\share\project")
    single = (tmp_path / "one.py").resolve()
    single.write_text("x = 1\n")
    with pytest.raises(ValueError):
        validate_root(str(single))
    (tmp_path / "home").mkdir()
    with pytest.raises(ValueError, match="state directory"):
        validate_root(str((tmp_path / "home").resolve()))
    with pytest.raises(ValueError, match="not found"):
        validate_root(str((tmp_path / "missing").resolve()))


def test_junction_and_symlink_roots_are_refused(tmp_path):
    real = (tmp_path / "real").resolve()
    real.mkdir()
    alias = tmp_path.resolve() / "alias"
    if os.name == "nt":
        made = subprocess.run(["cmd", "/c", "mklink", "/J", str(alias), str(real)], capture_output=True)
        if made.returncode:
            pytest.skip("Junction creation unavailable")
    else:
        alias.symlink_to(real, target_is_directory=True)
    with pytest.raises(ValueError, match="real folder"):
        validate_root(str(alias))


def test_writable_policy():
    assert writable("src/app.py") == "src/app.py"
    assert writable("tests/test_app.py") == "tests/test_app.py"
    for path in (".github/workflows/x.py", ".env", "setup.py", "config.toml", "node_modules/a.js",
                 "src/../x.py", "C:/x.py", "a:stream.py", "CON.py", "docs/readme.md"):
        with pytest.raises(ValueError):
            writable(path)


def test_arabic_names_spaces_and_line_endings_survive(engine, space, tmp_path):
    root = (tmp_path / "مشروع تجريبي").resolve()
    root.mkdir()
    (root / "حساب الفاتورة.py").write_bytes(b"def total(x)\n    return x\n")
    (root / "keep.py").write_bytes(b"x = 1")  # no final newline, untouched
    pid = space.link(str(root))["project_id"]
    preview = space.preview(repair(engine, pid)["id"])
    space.commit(preview["id"], preview["confirmation"])
    assert (root / "حساب الفاتورة.py").read_bytes() == b"def total(x):\n    return x\n"
    assert (root / "keep.py").read_bytes() == b"x = 1"


@pytest.fixture
def cloud(monkeypatch):
    responses = {}

    def infer(op, **kw):
        return {"content": json.dumps(responses.get(kw["stage"], "OK")), "cost": 0.0, "tokens": 0}

    monkeypatch.setattr(access, "credential", lambda: "test")
    monkeypatch.setattr(access, "request", infer)
    return responses


def test_ai_mission_edit_and_new_test_file_then_rollback(engine, space, folder, cloud):
    """The brief's success example, with a mocked hosted model and a mocked isolated runner."""
    (folder / "shipping.py").write_text("def cost(weight):\n    return weight * 2\n")
    pid = space.link(str(folder))["project_id"]
    original = hashes(folder)
    cloud.update(
        planner={"agents": ["review", "repair", "tests", "judge"], "focus": ["shipping.py"],
                 "outputs": ["tests/test_shipping.py"], "reason": "Add invoice", "criteria": "Totals add up"},
        implement={"files": {"shipping.py": "def cost(weight):\n    return weight * 2\n\n\n"
                                            "def invoice(weights):\n    return sum(cost(w) for w in weights)\n"}},
        tests={"files": {"tests/test_shipping.py": "import unittest\nfrom shipping import invoice\n\n\n"
                                                   "class T(unittest.TestCase):\n    def test_sum(self):\n"
                                                   "        self.assertEqual(invoice([1, 2]), 6)\n"}})
    mission = transact(engine, pid, "create", goal="add an invoice function", recipe="autonomous", model=True)
    run_id = transact(engine, pid, "approve", mission["id"])["run_id"]
    engine.executor.shutdown(wait=True)
    run = engine.store.run(run_id)
    assert run["status"] == "completed", run["events"][-1]
    preview = space.preview(run_id)
    assert {o["path"]: o["kind"] for o in preview["operations"]} == {
        "shipping.py": "modify", "tests/test_shipping.py": "create"}
    assert preview["functional"] and preview["eligible"]
    assert hashes(folder) == original
    tx = space.commit(preview["id"], preview["confirmation"])
    assert (folder / "tests" / "test_shipping.py").exists()
    assert "def invoice" in (folder / "shipping.py").read_text()
    assert (folder / ".git" / "index").read_bytes() == b"staged-index"
    assert (folder / "notes.md").read_bytes() == b"draft notes, not saved anywhere else\n"
    back = space.rollback_preview(tx["id"])
    assert {o["kind"] for o in back["operations"]} == {"restore", "remove"}
    space.rollback(back["id"], back["confirmation"])
    assert hashes(folder) == original
    assert not (folder / "tests").exists()


def test_rollback_keeps_a_created_folder_that_gained_other_files(engine, space, folder, cloud):
    (folder / "shipping.py").write_text("def cost(weight):\n    return weight * 2\n")
    pid = space.link(str(folder))["project_id"]
    cloud.update(
        planner={"agents": ["review", "repair", "tests", "judge"], "focus": ["shipping.py"],
                 "outputs": ["tests/test_shipping.py"], "reason": "r", "criteria": "c"},
        implement={"files": {"shipping.py": "def cost(weight):\n    return weight * 3\n"}},
        tests={"files": {"tests/test_shipping.py": "import unittest\n"}})
    mission = transact(engine, pid, "create", goal="triple cost", recipe="autonomous", model=True)
    run_id = transact(engine, pid, "approve", mission["id"])["run_id"]
    engine.executor.shutdown(wait=True)
    preview = space.preview(run_id)
    tx = space.commit(preview["id"], preview["confirmation"])
    (folder / "tests" / "mine.txt").write_text("user file")
    back = space.rollback_preview(tx["id"])
    space.rollback(back["id"], back["confirmation"])
    assert (folder / "tests" / "mine.txt").read_text() == "user file"
    assert not (folder / "tests" / "test_shipping.py").exists()


def test_new_file_that_appeared_after_preview_is_not_overwritten(engine, space, folder, cloud):
    (folder / "shipping.py").write_text("def cost(weight):\n    return weight * 2\n")
    pid = space.link(str(folder))["project_id"]
    cloud.update(
        planner={"agents": ["review", "repair", "tests", "judge"], "focus": ["shipping.py"],
                 "outputs": ["tests/test_shipping.py"], "reason": "r", "criteria": "c"},
        implement={"files": {"shipping.py": "def cost(weight):\n    return weight * 3\n"}},
        tests={"files": {"tests/test_shipping.py": "import unittest\n"}})
    mission = transact(engine, pid, "create", goal="triple cost", recipe="autonomous", model=True)
    run_id = transact(engine, pid, "approve", mission["id"])["run_id"]
    engine.executor.shutdown(wait=True)
    preview = space.preview(run_id)
    (folder / "tests").mkdir()
    (folder / "tests" / "test_shipping.py").write_text("# mine\n")
    with pytest.raises(Conflict):
        space.commit(preview["id"], preview["confirmation"])
    assert (folder / "tests" / "test_shipping.py").read_text() == "# mine\n"
    assert (folder / "shipping.py").read_text() == "def cost(weight):\n    return weight * 2\n"


def test_discovery_includes_disconnected_test_folders(tmp_path):
    import shlex
    import sys

    example = "import unittest\nclass Sample(unittest.TestCase):\n    def test_result(self): "
    files = {"tests/test_pass.py": example + "pass",
             "backend/tests/test_fail.py": example + "self.fail()",
             "tests/sub/__init__.py": "", "tests/sub/test_nested.py": example + "pass"}
    for path, source in files.items():
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source)
    command = runners.available_checks(files)[0][2]
    results = {}
    for part in command.split(" && "):
        args = shlex.split(part)
        results[args[args.index("-s") + 1]] = subprocess.run(
            [sys.executable, *args[1:]], cwd=tmp_path, capture_output=True).returncode
    assert results == {"./tests": 0, "./backend/tests": 1}
