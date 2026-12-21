import json
import pytest
from typer.testing import CliRunner

from islam_space_orchestrator import access, admin
from islam_space_orchestrator.cli import app
from islam_space_orchestrator.engine import Engine


def run_job(tmp_path):
    engine = Engine(tmp_path, seed=False)
    try:
        p = engine.store.add_project("Fixture", "editor", {"sum.py":"n=1"}, "test")
        return engine.start(p["id"], "repair", "change n", True, False, background=False)
    finally:
        engine.executor.shutdown()


def test_seven_roles_share_one_job(tmp_path, monkeypatch):
    trace = []
    def gateway(op, **args):
        assert op == "infer"
        trace.append((args["job"], args["stage"]))
        patch = {"repair":{"sum.py":"n=2","rogue.py":"no"},
                 "tests":{"sum.py":"n=0","tests/test_sum.py":"assert True"}}
        content = json.dumps({"files":patch.get(args["stage"],{})})
        return dict(tokens=12, cost=.0001, content=content)
    monkeypatch.setattr(access, "credential", lambda: "test-token")
    monkeypatch.setattr(access, "request", gateway)
    r = run_job(tmp_path)
    assert r["status"] == "completed" and r["model_calls"] == 7
    assert r["ai_cost"] == pytest.approx(.0007)
    assert len({j for j,s in trace}) == 1
    assert {s for j,s in trace[:2]} == {"review", "security"}
    assert {s for j,s in trace[2:4]} == {"performance", "architecture"}
    assert [s for j,s in trace[4:]] == ["repair","tests","judge"]
    assert {c["path"]:c["after"] for c in r["changes"]} == {"sum.py":"n=2","tests/test_sum.py":"assert True"}
    assert "test-token" not in json.dumps(r)


def test_no_admin_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(access, "credential", lambda: None)
    monkeypatch.setattr(access, "request", lambda *a, **k: pytest.fail("unexpected call"))
    r = run_job(tmp_path)
    assert r["status"] == "failed" and r["model_calls"] == 0


def test_budget_denial_stops_run(tmp_path, monkeypatch):
    def deny(*args, **kwargs):
        raise ValueError("budget_limit")
    monkeypatch.setattr(access, "credential", lambda: "test-token")
    monkeypatch.setattr(access, "request", deny)
    r = run_job(tmp_path)
    assert r["status"] == "failed" and r["model_calls"] == 1
    assert r["events"][-1]["message"] == "budget_limit"


def test_create_user_arguments(monkeypatch):
    def mock(op, **kw):
        assert op == "create"
        assert kw == dict(name="ahmed",quota=5,budget=.02,admin=True)
        return {"token":"example-only"}
    monkeypatch.setattr(admin,"request",mock)
    result = CliRunner().invoke(app,["admin","create-user","ahmed","--limit","5"])
    assert result.exit_code == 0 and "example-only" in result.output


def test_reject_malformed_token():
    with pytest.raises(ValueError,match="Invalid token format"):
        access.request("me",token="not-a-token")



@pytest.mark.parametrize("reply", ["empty_response", "response_truncated", "bad_json", "blank"])
def test_incomplete_fixer_holds_writes_and_preserves_reviews(tmp_path, monkeypatch, reply):
    def gateway(op, **args):
        content = "Review\nSecond line"
        if args["stage"] == "repair":
            if reply in ("empty_response", "response_truncated"):
                raise access.InferenceError(reply, dict(tokens=12, cost=.0001))
            content = "  " if reply == "blank" else "{"
        return dict(tokens=12, cost=.0001, content=content)
    monkeypatch.setattr(access, "credential", lambda: "test-token")
    monkeypatch.setattr(access, "request", gateway)
    r = run_job(tmp_path)
    assert r["status"] == "needs_review" and not r["quality"]["passed"]
    assert not r["changes"] and r["model_calls"] == 7
    assert r["ai_tokens"] == 84 and r["ai_cost"] == pytest.approx(.0007)
    assert r["nodes"]["repair"] == "blocked" and r["nodes"]["judge"] == "completed"
    assert r["checks"]["after"] == r["checks"]["before"] != []
    assert r["coverage"]["repair"]["retries"] == 1
    assert len(r["ai_notes"]) == 5 and r["events"][-1]["status"] == "blocked"
