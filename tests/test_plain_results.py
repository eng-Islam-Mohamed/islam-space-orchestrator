"""What a result says about itself: fixed or still there, right plurals, readable output, tests that really ran."""
import io
import subprocess
import sys

import pytest

from islam_space_orchestrator import cli, quality, runners
from islam_space_orchestrator.decisions import remember
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.messages import explain
from islam_space_orchestrator.missions import transact


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    engine = Engine(tmp_path / "state", seed=False)
    yield engine
    engine.executor.shutdown()


def test_each_problem_is_called_fixed_or_still_there(engine):
    files = {"main.py": "def total(items)\n    return sum(items)\n", "old.py": "def f(x):\n    return eval(x)\n"}
    run = engine.start(engine.store.add_project("shop", "editor", files)["id"], "repair", "", False, False, background=False)
    said = {f["path"]: state for f, state in zip(run["findings"], quality.outcomes(run))}
    assert said == {"main.py": "fixed", "old.py": "still there"}
    messages = " ".join(event["message"] for event in run["events"])
    assert "Read 2 files in 1 language" in messages and "1 security finding" in messages and "1 security findings" not in messages
    assert "Proposed 1 changed file" in messages


def test_a_run_without_a_grade_does_not_print_none(engine, capsys):
    run = engine.start(engine.store.add_project("shop", "editor", {"a.py": "x = 1\n"})["id"], "review", "", False, False, background=False)
    run.update(status="failed", snapshots=None)
    run["quality"] = quality.evaluate(run)
    from rich.console import Console
    cli.show_report(Console(), run)
    printed = capsys.readouterr().out
    assert "None" not in printed and "No grade" in printed and "old version" not in printed


@pytest.mark.parametrize("day,good", [("2090-12-31", True), ("2090-12-31T10:00:00+02:00", True), ("2020-01-01", False), ("tomorrow", False)])
def test_a_rule_ends_on_a_plain_day(engine, day, good):
    pid = engine.store.add_project("shop", "editor", {"a.py": "x = 1\n"})["id"]
    if good:
        assert remember(engine.store, pid, "add", "Prices in DZD", expires=day)[0]["expires"].startswith("2090-12-31")
    else:
        with pytest.raises(ValueError, match="day"):
            remember(engine.store, pid, "add", "Prices in DZD", expires=day)


def test_an_unknown_action_names_the_right_ones(engine):
    pid = engine.store.add_project("shop", "editor", {"a.py": "x = 1\n"})["id"]
    with pytest.raises(ValueError, match="Use list, add"):
        remember(engine.store, pid, "fly")
    with pytest.raises(ValueError, match="Use create, list"):
        transact(engine, pid, "fly")
    with pytest.raises(ValueError, match="as the kind"):
        remember(engine.store, pid, "add", "Prices in DZD", kind="cake")


def test_a_wrong_link_or_path_has_no_system_error():
    from islam_space_orchestrator.sources import open_source
    for link in ("http://github.com/a/b", "ftp://example.com/a", "git@github.com:a/b.git", "HTTP://github.com/a/b"):
        with pytest.raises(ValueError, match="https://"):
            open_source(link)
    error = OSError(22, "La syntaxe du nom de fichier est incorrecte", "a|b")
    error.winerror = 123
    assert explain(error) == "This is not the path of a file or folder: a|b"


def test_names_in_every_alphabet_can_be_written_to_a_file(monkeypatch):
    monkeypatch.delenv("PYTHONIOENCODING", raising=False)
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="cp1252"))
    assert cli.main(["--version"]) == 0
    print("متجر", flush=True)
    assert "متجر".encode() in raw.getvalue()


PLAIN = "from cart import total\n\n\ndef test_total():\n    assert total([1, 2]) == 3\n"


@pytest.mark.parametrize("test,code,said", [
    (PLAIN, 0, "Ran 1 test"), (PLAIN.replace("== 3", "== 4"), 1, "FAILED"), ("def test_a(tmp_path):\n    pass\n", 0, "needs pytest"),
    ("import unittest\n\n\ndef test_a():\n    pass\n\n\nclass T(unittest.TestCase):\n    def test_b(self):\n        pass\n", 0, "Ran 2 tests")])
def test_plain_test_functions_run_without_pytest(tmp_path, test, code, said):
    (tmp_path / "cart.py").write_text("def total(items):\n    return sum(items)\n")
    (tmp_path / "test_cart.py").write_text(test)
    assert "python -c" in runners._unittest_command({"cart.py": "", "test_cart.py": test})
    done = subprocess.run([sys.executable, "-c", runners.PLAIN_RUNNER, "./test_cart.py"], cwd=tmp_path, capture_output=True, text=True)
    assert done.returncode == code and said in done.stdout, done.stdout + done.stderr


@pytest.mark.parametrize("output,code,status", [("Ran 0 tests in 0.0s\n\nNO TESTS RAN", 5, "blocked"), ("Ran 0 tests in 0.0s\n\nOK", 0, "blocked"),
    ("Ran 3 tests in 0.1s\n\nOK", 0, "passed"), ("Ran 3 tests in 0.1s\n\nFAILED", 1, "failed"), ("python: No module named pytest", 1, "blocked")])
def test_no_test_that_ran_is_not_a_failed_test(monkeypatch, output, code, status):
    monkeypatch.setattr(runners.shutil, "which", lambda name: "docker")

    def docker(args, stdout, **_):
        stdout.write(output.encode())
        return subprocess.CompletedProcess(args, code)
    monkeypatch.setattr(runners.subprocess, "run", docker)
    assert runners.docker_check({"a.py": "x = 1\n"}, "Python tests", "python:3.12-slim", "true")["status"] == status


def test_the_drawing_shows_the_verdict_without_the_line_for_the_app():
    from islam_space_orchestrator.mesh_art import transmissions
    run = {"events": [{"at": 1.0, "stage": "judge", "status": "completed", "message": "All good.\n\nREMAINING: none"}]}
    assert transmissions(run)[-1][-1] == "verdict: All good"


@pytest.mark.parametrize("output", [
    "failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct",
    "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?",
    "docker: error during connect: this error may indicate that the docker daemon is not running"])
def test_a_closed_docker_is_not_a_failed_test(monkeypatch, output):
    def closed(args, stdout, **kwargs):
        stdout.write(output.encode())
        return subprocess.CompletedProcess(args, 1)
    monkeypatch.setattr(runners.shutil, "which", lambda name: "docker")
    monkeypatch.setattr(runners.subprocess, "run", closed)
    result = runners.docker_check({"a.py": "x = 1\n"}, "Python tests", "python:3.12-slim", "python -m unittest")
    assert result["status"] == "blocked" and "Open Docker Desktop" in result["output"]


def test_a_test_that_speaks_about_docker_can_still_fail(monkeypatch):
    def failing(args, stdout, **kwargs):
        stdout.write(b"FAIL: test_port\nCannot connect to the Docker daemon")
        return subprocess.CompletedProcess(args, 1)
    monkeypatch.setattr(runners.shutil, "which", lambda name: "docker")
    monkeypatch.setattr(runners.subprocess, "run", failing)
    assert runners.docker_check({"a.py": "x = 1\n"}, "Python tests", "python:3.12-slim", "x")["status"] == "failed"


@pytest.mark.parametrize("status,text,said", [
    ("failed", "FAILED (failures=1)", "The project's own tests did not pass"),
    ("blocked", "The isolated test could not finish in time.", "The project's own tests could not run"),
    ("blocked", "Docker is not running, so the tests did not run. Open Docker Desktop, then try again.",
     "Docker is not running, so the tests did not run. Open Docker Desktop, then try again")])
def test_the_result_tells_a_failed_test_from_one_that_did_not_run(status, text, said):
    shot = {"findings": [], "files": 1}
    run = {"status": "needs_review", "tests_requested": True, "changes": [], "snapshots": {"before": shot, "after": shot},
           "checks": {"before": [], "after": [{"name": "Python tests", "status": status, "output": text}]}}
    reasons = quality.evaluate(run)["reasons"]
    assert said in reasons and ("The project's own tests did not pass" in reasons) == (status == "failed")


@pytest.mark.parametrize("note,comments", [
    ("All functions in `shop.py` have matching brackets. `shop.py:42` has `:`.\n\nNo verified issues.\n\nREMAINING: none", False),
    ("shop.py:3 handles 0. No verified issues remain.\n\nREMAINING: none", False),
    ("Repairs landed in shop.py. Only a small note: line 16 of shop.py is long.\n\nREMAINING: none", True),
    ("shop.py: now correct.\n\nNo verified issues.", True)])
def test_a_last_review_without_problems_is_not_called_comments(note, comments):
    shot = {"findings": [], "files": 1}
    run = {"status": "completed", "tests_requested": False, "ai_notes": {"judge": note}, "map": {"nodes": [{"id": "shop.py"}]},
           "changes": [{"path": "shop.py", "before": "x = 0\n", "after": "x = 1\n"}], "snapshots": {"before": shot, "after": shot},
           "checks": {"before": [], "after": []}}
    run["quality"] = quality.evaluate(run)
    said = " ".join(quality.verdict(run)["text"])  # Without the last line of JUDGE, the app stays careful.
    assert ("has comments about shop.py" in said or "still sees a problem in shop.py" in said) == comments
