"""Rules reach the agents, protected files stay as they are, and every surface explains a result the same way."""

import asyncio
import json

import pytest

from islam_space_orchestrator import access, analysis, quality
from islam_space_orchestrator.decisions import RULE_SPACE, guidance, remember
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.missions import transact
from islam_space_orchestrator.reporting import html_report
from islam_space_orchestrator.workspace import Workspace

SHOP = {"shop/price.py": "def total(price, percent):\n    return price * percent\n",
        "payments/card.py": "def charge(amount):\n    return amount * 2\n"}


@pytest.fixture
def ai(monkeypatch, tmp_path):
    """An engine whose AI requests are recorded and answered here. `answers` maps a stage to its reply."""
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    sent, answers = [], {}

    def request(op, **fields):
        sent.append((fields["stage"], json.loads(fields["input"])))
        reply = answers.get(fields["stage"], "No verified issues.")
        return {"content": reply if isinstance(reply, str) else json.dumps(reply), "cost": 0, "tokens": 1}
    monkeypatch.setattr(access, "credential", lambda *a, **k: "fixture")
    monkeypatch.setattr(access, "request", request)
    monkeypatch.setattr(access, "wait_for_result", lambda result, *a: result)
    answers.update(repair={"edits": [], "files": {}}, tests={"files": {}})
    engine = Engine(tmp_path, seed=False)
    return engine, engine.store.add_project("Shop", "editor", SHOP, "")["id"], sent, answers


def edit(path, old, new):
    return {"edits": [{"path": path, "old": old, "new": new}], "files": {}}


def test_rules_and_protected_paths_reach_every_agent(ai):
    engine, project, sent, _ = ai
    remember(engine.store, project, "add", "Keep every price in EUR")
    remember(engine.store, project, "add", "payments/", kind="protect")
    remember(engine.store, project, "add", "The old API closes in March", kind="note")
    idea = remember(engine.store, project, "add", "Round to two digits", kind="suggestion")[0]
    engine.start(project, "repair", "", True, False, background=False)
    assert {stage for stage, _ in sent} >= {"review", "security", "performance", "architecture", "repair", "judge"}
    for _, request in sent:
        assert request["project_rules"]["rules"] == ["Keep every price in EUR"]
        assert request["protected_paths"]["paths"] == ["payments"]
        assert "March" not in json.dumps(request)
    remember(engine.store, project, "pin", key=idea["id"])
    sent.clear()
    engine.start(project, "review", "", True, False, background=False)
    assert "Round to two digits" in sent[0][1]["project_rules"]["rules"]


def test_rules_reach_the_planner(ai):
    engine, project, sent, answers = ai
    remember(engine.store, project, "add", "Keep every price in EUR")
    answers["planner"] = {"agents": ["review", "repair", "tests", "judge"], "focus": ["shop/price.py"],
                          "outputs": ["tests/test_tax.py"], "reason": "r", "criteria": "c"}
    mission = transact(engine, project, "create", goal="add tax", model=True, recipe="autonomous")
    assert mission["status"] == "awaiting_approval"
    assert sent[0][0] == "planner" and sent[0][1]["project_rules"]["rules"] == ["Keep every price in EUR"]


def test_protected_file_stays_and_other_fixes_can_be_kept(ai):
    engine, project, _, answers = ai
    remember(engine.store, project, "add", "payments/card.py", kind="protect")
    answers["review"] = "- `shop/price.py:2` wrong discount\n- `payments/card.py:2` charges twice"
    answers["repair"] = {"edits": [{"path": "shop/price.py", "old": "price * percent", "new": "price * (1 - percent / 100)"},
                                   {"path": "payments/card.py", "old": "amount * 2", "new": "amount"}], "files": {}}
    run = engine.start(project, "repair", "", True, False, background=False)
    assert [change["path"] for change in run["changes"]] == ["shop/price.py"]
    assert any("payments/card.py" in event["message"] and "protected" in event["message"] for event in run["events"])
    engine.store.apply(run["id"])


def test_rules_have_a_size_that_always_fits(ai):
    engine, project, sent, _ = ai
    for number in range(RULE_SPACE // 400):
        remember(engine.store, project, "add", f"{number} " + "ق" * 398)
    with pytest.raises(ValueError, match="3,000 characters"):
        remember(engine.store, project, "add", "x" * 400)
    engine.store.edit_project(project, 1, {"big.js": "a" * 90_000})
    run = engine.start(project, "repair", "ه" * 1200, True, False, background=False)
    assert run["status"] == "completed", run["events"][-1]
    assert sum(len(request["source"].get("big.js", "")) for stage, request in sent if stage == "review") == 90_000 + len("1\t")
    assert all(len(json.dumps(request, ensure_ascii=False, separators=(",", ":")).encode()) <= 32_000 for _, request in sent)


def test_guidance_ignores_expired_and_unpinned_entries():
    entry = dict(approved=True, expires="", kind="rule", text="a")
    assert guidance([entry, {**entry, "approved": False}, {**entry, "expires": "2020-01-01T00:00:00+00:00"}])["rules"] == ["a"]


def test_a_check_that_found_problems_never_says_nothing_had_to_be_changed(ai):
    engine, project, _, answers = ai
    answers["security"] = "Verified issues:\n- `payments/card.py:2` charges the customer twice"
    run = engine.start(project, "security", "", True, False, background=False)
    assert run["status"] == "completed" and quality.attention(run)
    assert quality.explain(run) == {"title": "Problems found", "fixable": True,
                                    "detail": "The AI agents described problems in 1 file: payments/card.py"}
    assert not run["quality"]["passed"] and "Problems found" in html_report(run)
    answers["security"] = "No verified issues."
    clean = engine.start(project, "security", "", True, False, background=False)
    assert not quality.attention(clean) and clean["quality"]["passed"]
    assert "Nothing had to be changed" in html_report(clean)


def test_free_check_explains_what_it_cannot_fix(tmp_path):
    engine = Engine(tmp_path, seed=False)
    project = engine.store.add_project("Calc", "editor", {"calc.py": "def run(x):\n    return eval(x)\n"}, "")["id"]
    found = quality.explain(engine.start(project, "security", "", False, False, background=False))
    assert found["fixable"] and found["detail"] == "Found 1 serious problem"
    found = quality.explain(engine.start(project, "repair", "", False, False, background=False))
    assert not found["fixable"] and "Turn AI on" in found["detail"]


@pytest.mark.parametrize("path,line,flagged", [
    ("a.ts", "while ((m = pattern.exec(text)) !== null) {}", False), ("a.js", "const f = eval(text)", True),
    ("a.js", "const f = new Function(text)", True), ("a.js", "window.eval(text)", True), ("a.js", "ok ? 1 :eval(text)", True),
    ("a.php", "$db->exec($sql);", False), ("a.php", "exec($command);", True), ("a.py", "def exec(self, sql):", False),
    ("a.py", "ast.literal_eval(text)", False), ("a.py", "exec(text)", True), ("a.java", "Runtime.getRuntime().exec(name);", True)])
def test_dynamic_evaluation_is_told_apart_from_methods(path, line, flagged):
    assert bool(analysis.findings({path: line + "\n"}, "security")) is flagged


def test_report_marks_what_is_fixed(tmp_path):
    engine = Engine(tmp_path, seed=False)
    source = "def total(items)\n    return eval(items)\n"
    project = engine.store.add_project("Calc", "editor", {"calc.py": source}, "")["id"]
    html = html_report(engine.start(project, "repair", "", False, False, background=False))
    assert '<span class="tag fixed">fixed</span>' in html and '<span class="tag still-there">still there</span>' in html
    assert "Grade of the original code: <b>45</b>. Grade after the changes: <b>80</b>." in html


def test_old_problems_do_not_block_saving_but_new_ones_do(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    engine = Engine(tmp_path / "state", seed=False)
    folder = tmp_path / "Shop"
    folder.mkdir()
    old = "".join(f"def run{n}(x):\n    return eval(x)\n" for n in range(3))
    (folder / "calc.py").write_text(old, encoding="utf-8", newline="\n")
    (folder / "price.py").write_text("def total(a)\n    return a\n", encoding="utf-8", newline="\n")
    space = Workspace(engine.store, verifier=lambda files, tests: [
        {"name": item["path"], "status": "passed" if item["passed"] else "failed", "output": item["message"]}
        for item in analysis.syntax_checks(files)])
    project = space.link(str(folder))["project_id"]
    run = engine.start(project, "repair", "", False, False, background=False)
    assert [change["path"] for change in run["changes"]] == ["price.py"]
    preview = space.preview(run["id"])
    assert preview["eligible"], preview["blockers"]
    assert any("3 serious problems were already in your code" in note for note in preview["notes"])
    assert not preview["gate"]["passed"]  # The grade stays honest. Only saving is allowed.
    worse = {**run["changes"][0], "after": "def total(a):\n    return eval(a)\n"}
    monkeypatch.setattr(engine.store, "run", lambda key, original=engine.store.run: {**original(key), "changes": [worse]})
    preview = space.preview(run["id"])
    assert not preview["eligible"] and "add 1 serious problem" in " ".join(preview["blockers"])
    # A preview writes nothing.
    assert (folder / "price.py").read_text(encoding="utf-8") == "def total(a)\n    return a\n"


def test_console_wraps_its_log_again_when_the_width_changes(tmp_path):
    from islam_space_orchestrator.terminal import RichLog, Terminal
    engine = Engine(tmp_path, seed=False)
    project = engine.store.add_project("Calc", "editor", {"calc.py": "x = 1\n"}, "")["id"]
    run = engine.start(project, "review", "", False, False, background=False)
    run["events"][-1]["message"] = "word " * 60
    engine.store.save_run(run)

    async def check():
        app = Terminal(engine, "http://127.0.0.1:1", project, motion=False)
        app.run_id = run["id"]
        async with app.run_test(size=(170, 48)) as pilot:
            await pilot.pause(.5)
            stream = app.query_one("#stream", RichLog)
            for wide in (True, False, True):
                await pilot.resize_terminal(170 if wide else 100, 48)
                app.refresh_state()
                await pilot.pause(.4)
                app.refresh_state()
                await pilot.pause(.2)
                longest = max(line.cell_length for line in stream.lines)
                assert stream.size.width - 12 <= longest <= stream.size.width, (wide, longest, stream.size.width)
    asyncio.run(check())


def test_result_sentence_does_not_repeat_itself(ai):
    engine, project, _, answers = ai
    answers["repair"] = edit("shop/price.py", "price * percent", "price * (1 - percent / 100)")
    run = engine.start(project, "repair", "", True, False, background=False)
    words = " ".join(quality.verdict(run)["text"])
    assert quality.verdict(run)["title"] == "1 file was fixed"
    assert "no problem before or after the changes" in words and "comments" not in words
