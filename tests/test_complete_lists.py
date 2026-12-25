"""Every problem that a reviewer names reaches FIXER, and what JUDGE still sees is corrected or said."""
import json

import pytest

from islam_space_orchestrator import access, quality
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.hosted import Hosted, numbered

CODE = "".join(f"def f{n}():\n    return {n}\n" for n in range(1, 21))


def run_with(tmp_path, monkeypatch, answers, files=None, goal="fix"):
    """A complete repair run in which `answers` maps each agent to its answers, first call first."""
    calls = []

    def gateway(op, **args):
        payload = json.loads(args["input"])
        calls.append((args["stage"], args["again"], payload))
        turn = sum(stage == args["stage"] for stage, *_ in calls) - 1
        given = answers.get(args["stage"], ["No verified issues."])
        answer = given[min(turn, len(given) - 1)]
        return dict(tokens=1, cost=.0001, content=answer if isinstance(answer, str) else json.dumps(answer))
    monkeypatch.setattr(access, "credential", lambda: "test-token")
    monkeypatch.setattr(access, "request", gateway)
    engine = Engine(tmp_path, seed=False)
    try:
        project = engine.store.add_project("Fixture", "editor", files or {"sum.py": CODE}, "test")
        return engine.start(project["id"], "repair", goal, True, False, background=False), calls
    finally:
        engine.executor.shutdown()


def edits(*pairs):
    return {"edits": [{"path": "sum.py", "old": old, "new": new} for old, new in pairs], "files": {}}


NONE = {"edits": [], "files": {}}


def test_fixer_and_judge_get_every_line_of_a_long_list(tmp_path, monkeypatch):
    listed = "\n".join(f"- sum.py:{n * 2} returns {n}, but the caller expects {n} as text and fails." for n in range(1, 21))
    assert len(listed) > 1200
    run, calls = run_with(tmp_path, monkeypatch, {
        "review": [listed], "repair": [edits(("return 20", "return '20'"))], "tests": [NONE], "judge": ["REMAINING: none"]})
    for stage in ("repair", "judge"):
        payload = next(payload for name, _, payload in calls if name == stage)
        assert payload["notes"]["review"] == listed
        assert "task" in payload
    cited = next(payload for name, _, payload in calls if name == "repair")["cited"]
    assert cited["sum.py:40"] == "return 20" and len(cited) == 20
    assert run["changes"][0]["after"] == CODE.replace("return 20", "return '20'") and run["quality"]["passed"]


def test_reviewers_read_numbered_lines_and_fixer_reads_the_real_text(tmp_path, monkeypatch):
    _, calls = run_with(tmp_path, monkeypatch, {
        "review": ["sum.py:1 is wrong"], "repair": [edits(("return 20", "return 0"))], "tests": [NONE]})
    for stage, _, payload in calls:
        text = payload["source"]["sum.py"]
        if stage in {*quality.REVIEWERS, "judge"}:
            assert text.startswith("1\tdef f1():\n2\t    return 1\n") and "40\t    return " in text
        else:
            assert "\t" not in text


def test_what_judge_still_sees_is_corrected_and_judged_again(tmp_path, monkeypatch):
    run, calls = run_with(tmp_path, monkeypatch, {
        "review": ["sum.py:2 and sum.py:4 are wrong"],
        "repair": [edits(("return 1\n", "return 100\n"))], "tests": [NONE],
        "judge": ["- sum.py:4 still returns 2.\nREMAINING: sum.py:4", "All good.\nREMAINING: none"],
        "retry1": [edits(("return 2\n", "return 200\n"))]})
    assert [(stage, again) for stage, again, _ in calls[4:]] == [
        ("repair", False), ("tests", False), ("judge", False), ("retry1", False), ("judge", True)]
    correction = calls[-2][2]
    assert "still returns 2" in correction["feedback"] and correction["cited"] == {"sum.py:4": "return 2"} and not correction["notes"]
    after = run["changes"][0]["after"]
    assert "return 100\n" in after and "return 200\n" in after
    assert run["status"] == "completed" and run["quality"]["passed"] and not quality.doubt(run)
    assert run["ai_notes"]["judge"].startswith("All good")


@pytest.mark.parametrize("correction", [NONE, "{", edits(("return 2\n", "return (\n"))])
def test_a_problem_that_stays_is_said_and_holds_the_result(tmp_path, monkeypatch, correction):
    run, _ = run_with(tmp_path, monkeypatch, {
        "review": ["sum.py:2 is wrong"], "repair": [edits(("return 1\n", "return 100\n"))], "tests": [NONE],
        "judge": ["- sum.py:4 still returns 2.\n**REMAINING:** `sum.py:4`"], "retry1": [correction]})
    assert run["status"] == "completed" and "return 100" in run["changes"][0]["after"] and "return (" not in run["changes"][0]["after"]
    assert run["nodes"]["repair"] == run["nodes"]["judge"] == "completed"
    assert not run["quality"]["passed"] and run["quality"]["after"] == 100
    assert run["quality"]["reasons"] == ["The final AI review still sees a problem in sum.py:4"]


def test_a_change_that_does_not_fit_is_asked_for_again(tmp_path, monkeypatch):
    bad = edits(("return 1", "return 100"), ("return 20", "return 0"))  # "return 1" occurs in several lines
    good = edits(("return 1\n", "return 100\n"), ("return 20", "return 0"))
    run, calls = run_with(tmp_path, monkeypatch, {"review": ["sum.py:2 is wrong"], "repair": [bad, good], "tests": [NONE]})
    again = [payload for stage, again, payload in calls if stage == "repair" and again]
    assert len(again) == 1 and '"return 1"' in json.loads('"' + again[0]["feedback"].replace("\\", "\\\\").replace('"', '\\"') + '"')
    assert "return 100\n" in run["changes"][0]["after"] and "return 0" in run["changes"][0]["after"]


def test_changes_that_fit_stay_and_the_others_are_said(tmp_path, monkeypatch):
    bad = edits(("return 1", "return 100"), ("return 20", "return 0"))
    run, _ = run_with(tmp_path, monkeypatch, {"review": ["sum.py:2 is wrong"], "repair": [bad], "tests": [NONE]})
    assert run["changes"][0]["after"] == CODE.replace("return 20", "return 0")
    said = [event["message"] for event in run["events"] if event["stage"] == "repair" and event["status"] == "completed"]
    assert "1 suggested change does not fit your code and was left out" in said[0]


def test_long_lists_in_arabic_and_long_rules_leave_room_for_the_source(monkeypatch):
    sent = []

    def call(op, **args):
        assert len(json.dumps(args, ensure_ascii=False).encode()) < 35800 and len(args["input"].encode()) <= 32000
        sent.append(json.loads(args["input"]))
        return dict(content=json.dumps(NONE), tokens=1, cost=0)
    monkeypatch.setattr(access, "credential", lambda: "fixture")
    monkeypatch.setattr(access, "request", call)
    ai = Hosted({"model_calls": 0, "findings": [], "goal": "أصلح " * 240, "rules": ["قاعدة " * 80] * 6})
    note = "\n".join(f"- sum.py:{n} هذا السطر خطأ ويجب إصلاحه الآن قبل النشر" for n in range(1, 200))
    ai.run["ai_notes"] = dict.fromkeys(quality.REVIEWERS, note)
    ai.ask("repair", {"sum.py": CODE * 30})
    assert sent and all(payload["notes"]["review"].startswith("- sum.py:1 ") for payload in sent)


@pytest.mark.parametrize("note,places", [
    ("REMAINING: none", []),
    ("Fine.\n\nREMAINING: sum.py:4, sum.py:9-12", ["sum.py:4", "sum.py:9-12"]),
    ("- `sum.py:4` loops for ever.", ["sum.py"]),                  # JUDGE forgot its last line
    ("No verified issues.", []),
    ("Dismissed claims: sum.py:3 is right.", []),
])
def test_the_last_line_of_judge(note, places):
    run = {"changes": [{"path": "sum.py"}], "map": {"nodes": [{"id": "sum.py"}]}, "ai_notes": {"judge": note}}
    assert quality.doubts(run) == places


def test_line_numbers_match_the_editor():
    assert numbered("a\r\nb\n\nc") == "1\ta\r\n2\tb\n3\t\n4\tc"
