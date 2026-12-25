"""Saving works for every language and every project. What nothing could check is said, never hidden."""
import json

import pytest

from islam_space_orchestrator import analysis, quality, runners
from islam_space_orchestrator.account import remember
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.sources import LANGUAGES
from islam_space_orchestrator.store import Conflict
from islam_space_orchestrator.workspace import Workspace
from islam_space_orchestrator.workspace.service import VerificationFailed

TRY_TESTS = Engine.try_tests  # tests/conftest.py replaces it for every other test.
BROKEN, FIXED = "def total(items)\n    return sum(items)\n", "def total(items):\n    return sum(items)\n"
SUITE = "import unittest\nimport main\n\n\nclass T(unittest.TestCase):\n    def test_total(self):\n        self.assertEqual(main.total([1, 2]), 3)\n"


def syntax(files):
    return [{"name": item["path"], "status": "passed" if item["passed"] else "failed", "output": item["message"]}
            for item in analysis.syntax_checks(files)]


@pytest.fixture
def shop(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    engine = Engine(tmp_path / "state", seed=False)
    folder = tmp_path / "Shop"
    folder.mkdir()

    def make(files, *changes, verifier=lambda files, tests: syntax(files), **run):
        """A folder, and a finished run with these changes. The run is stored as the engine stores it."""
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text, encoding="utf-8", newline="\n")
        space = Workspace(engine.store, verifier=verifier)
        pid = space.link(str(folder))["project_id"]
        record = engine.start(pid, "review", "", False, False, background=False)
        read = engine.store.project(pid)["files"]
        after = {**read, **dict(changes)}
        record.update(workflow="repair", checks={"before": syntax(read), "after": syntax(after)},
                      snapshots={"before": quality.inspect_snapshot(read), "after": quality.inspect_snapshot(after)},
                      changes=[{"path": path, "before": read.get(path), "after": text,
                                "diff": analysis.diff_for(path, read.get(path), text)} for path, text in changes])
        failed = any(c["status"] == "failed" for c in record["checks"]["after"])
        record.update({"status": "needs_review" if failed else "completed", **run})
        with engine.store.connection(write=True) as db:
            engine.store.write(db, "runs", record)
        return space, record["id"], folder
    yield make
    engine.executor.shutdown()


def save(space, run):
    preview = space.preview(run)
    assert preview["eligible"], preview["blockers"]
    space.commit(preview["id"], preview["confirmation"])
    return preview


@pytest.mark.parametrize("ending", [".c", ".css", ".cs", ".go", ".html", ".java", ".lua", ".php", ".R", ".rb", ".rs", ".scss", ".sh", ".sql", ".vue"])
def test_a_language_without_a_check_can_be_saved_and_the_person_is_told(shop, ending):
    space, run, folder = shop({"cart" + ending: "one\n"}, ("cart" + ending, "two\n"))
    preview = save(space, run)
    assert any("no automatic check for these files" in note for note in preview["notes"])
    assert (folder / ("cart" + ending)).read_text(encoding="utf-8") == "two\n"


def test_tests_that_cannot_run_are_said_and_do_not_stop_the_person(shop):
    def blocked(files, tests):
        return [*syntax(files), {"name": "Python tests", "status": "blocked", "output": "Docker is unavailable."}]
    space, run, folder = shop({"main.py": BROKEN, "tests/test_main.py": SUITE}, ("main.py", FIXED), verifier=blocked)
    preview = save(space, run)
    assert any("did not run, so nothing proves" in note for note in preview["notes"]) and not preview["functional"]
    assert (folder / "main.py").read_text(encoding="utf-8") == FIXED


@pytest.mark.parametrize("before,saved", [("failed", True), ("passed", False), ("blocked", False)])
def test_only_tests_that_the_changes_break_stop_the_save(shop, before, saved):
    def suite(files, tests):
        status = "failed" if files["main.py"] == FIXED else before
        return [*syntax(files), {"name": "Python tests", "status": status, "output": "1 failed"}]
    space, run, folder = shop({"main.py": BROKEN, "tests/test_main.py": SUITE}, ("main.py", FIXED), verifier=suite)
    preview = space.preview(run)
    assert preview["eligible"] is saved and not preview["functional"]
    if saved:
        assert any("already failed before these changes" in note for note in preview["notes"])
    else:
        assert "Python tests did not pass" in preview["blockers"][0]
        with pytest.raises(VerificationFailed):
            space.commit(preview["id"], preview["confirmation"])
        assert (folder / "main.py").read_text(encoding="utf-8") == BROKEN


def test_an_old_broken_file_does_not_stop_the_other_fixes(shop):
    space, run, folder = shop({"main.py": BROKEN, "old/tool.py": "print 'hello'\n"}, ("main.py", FIXED))
    record = space.store.run(run)
    assert record["status"] == "needs_review" and quality.savable(record)
    save(space, run)
    assert (folder / "main.py").read_text(encoding="utf-8") == FIXED


def test_changes_that_break_a_file_are_never_saved(shop):
    space, run, folder = shop({"main.py": FIXED}, ("main.py", BROKEN))
    for action in (space.preview, space.store.apply):
        with pytest.raises(Conflict, match="break a check that passed before: main.py"):
            action(run)
    assert (folder / "main.py").read_text(encoding="utf-8") == FIXED


@pytest.mark.parametrize("status", ["running", "failed", "cancelled", "queued"])
def test_an_unfinished_run_is_never_saved(shop, status):
    space, run, _ = shop({"main.py": BROKEN}, ("main.py", FIXED), status=status)
    with pytest.raises(Conflict, match="Only a finished analysis"):
        space.preview(run)


def test_a_file_that_is_never_written_does_not_stop_the_others(shop):
    space, run, folder = shop({"main.py": BROKEN, "manage.py": "x = 1\n"}, ("main.py", FIXED), ("manage.py", "x = 2\n"))
    preview = save(space, run)
    assert [op["path"] for op in preview["operations"]] == ["main.py"]
    assert any("Not saved" in note and "manage.py" in note for note in preview["notes"])
    assert (folder / "manage.py").read_text(encoding="utf-8") == "x = 1\n"
    assert space.status(space.store.run(run)["project_id"])["state"] == "linked"


def test_only_files_that_are_never_written_are_refused(shop):
    space, run, _ = shop({"manage.py": "x = 1\n"}, ("manage.py", "x = 2\n"))
    with pytest.raises(ValueError, match="never writes this kind of file: manage.py"):
        space.preview(run)


@pytest.mark.parametrize("path,text,good", [
    ("tsconfig.json", '{\n  // Settings\n  "a": {"b": "http://x", /* c */ },\n}\n', True),
    (".vscode/settings.json", '{"a": [1, 2,],}', True),
    ("appsettings.Development.json", '{"a": 1} // end', True),
    ("tsconfig.json", '{"a": }', False),
    ("package.json", '{"a": 1,}', False),
    ("data.json", '{"a": 1,}', False),
    ("data.json", '{"a": 1} // no', False),
    ("rows.json", '{"a": 1}\n{"a": 2}\n', True),
    ("rows.json", '{"a": 1}\n{"a": \n', False),
    ("data.json", "", False),
])
def test_json_is_read_as_the_programs_that_use_it_read_it(path, text, good):
    assert analysis.syntax_checks({path: text})[0]["passed"] is good


def test_the_browser_gets_the_reason(shop):
    from islam_space_orchestrator.quality import unsavable
    space, run, _ = shop({"main.py": FIXED}, ("main.py", BROKEN))
    assert "main.py" in unsavable(space.store.run(run))
    assert json.dumps(unsavable(space.store.run(run)))


@pytest.mark.parametrize("status,kept,ran", [("passed", True, True), ("failed", False, False), ("blocked", True, False)])
def test_new_tests_run_when_docker_is_ready_and_failing_ones_are_left_out(tmp_path, monkeypatch, status, kept, ran):
    engine = Engine(tmp_path / "state", seed=False)
    monkeypatch.setattr(runners, "tests_ready", lambda files, project: (True, ""))
    monkeypatch.setattr(runners, "docker_check", lambda files, name, image, command: {"name": name, "status": status, "output": ""})
    run = {"project_id": "p", "tests_requested": False}
    tests, message = TRY_TESTS(engine, run, {"main.py": BROKEN}, {"main.py": FIXED}, {"tests/test_main.py": SUITE})
    assert bool(tests) is kept and run["tests_requested"] is ran and ("left out" in message) is not kept
    engine.executor.shutdown()


def test_new_tests_never_run_against_the_choice_of_the_person(tmp_path, monkeypatch):
    engine = Engine(tmp_path / "state", seed=False)
    monkeypatch.setattr(runners, "tests_ready", lambda files, project: (True, ""))
    monkeypatch.setattr(runners, "run_suites", lambda files: pytest.fail("Docker was used."))
    new = {"tests/test_main.py": SUITE}
    own = {"main.py": BROKEN, "tests/test_old.py": SUITE}
    assert TRY_TESTS(engine, {"project_id": "p", "tests_requested": False}, own, {}, new) == (new, "")
    remember(engine, docker=False)
    assert TRY_TESTS(engine, {"project_id": "p", "tests_requested": False}, {"main.py": BROKEN}, {}, new) == (new, "")
    engine.executor.shutdown()


def test_a_new_test_file_is_no_proof_for_the_code():
    run = {"checks": {"after": [{"name": "tests/test_page.py", "status": "passed"}]}, "new_tests": ["tests/test_page.py"],
           "changes": [{"path": "tests/test_page.py"}, {"path": "page.css"}]}
    assert quality.unread(run) == quality.UNCHECKED
    assert quality.untried(run) == "The new test file has not run yet"
    run["checks"]["after"] += [{"name": "Python tests", "status": "passed"}]
    assert not quality.unread(run) and not quality.untried(run)


def test_a_test_that_runs_code_does_not_stop_the_save(shop):
    """The AI may write a test that reads a notebook and runs it."""
    text = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        exec('x = 1', {})\n"
    space, run, folder = shop({"main.py": "x = 1\n"}, ("main.py", "x = 2\n"), ("tests/test_main.py", text))
    preview = save(space, run)
    assert preview["eligible"], preview["blockers"]
    from islam_space_orchestrator.analysis import findings
    assert [f["severity"] for f in findings({"tests/test_main.py": text, "main.py": "eval(input())\n"}, "security")] == ["low", "high"]


def test_every_language_is_read_and_may_be_saved(tmp_path):
    from islam_space_orchestrator.sources import checked_files, folder_files
    from islam_space_orchestrator.workspace.policy import writable
    names = [f"cart{ending}" for ending in LANGUAGES] + ["REPORT.SQL"]
    assert sorted(checked_files(dict.fromkeys(names, "x\n"))) == sorted(names)
    assert [writable(name) for name in names] == names
    for name in names:
        (tmp_path / name).write_text("one\n")
    assert len(folder_files(str(tmp_path))[1]) == len(names)
    for name in ("gradlew.bat", "setup.py", "notes.md"):
        with pytest.raises(ValueError):
            writable(name)
