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
    assert {s for j,s in trace[:4]} == {"review", "security", "performance", "architecture"}
    assert [s for j,s in trace[4:]] == ["repair","tests","judge"]
    assert {c["path"]:c["after"] for c in r["changes"]} == {"sum.py":"n=2","tests/test_sum.py":"assert True"}
    assert "test-token" not in json.dumps(r)


def test_no_admin_fallback(tmp_path, monkeypatch):
    monkeypatch.setattr(access, "credential", lambda: None)
    monkeypatch.setattr(access, "request", lambda *a, **k: pytest.fail("unexpected call"))
    r = run_job(tmp_path)
    assert r["status"] == "failed" and r["model_calls"] == 0


def test_a_refused_account_gets_the_whole_free_check(tmp_path, monkeypatch):
    def deny(*args, **kwargs):
        raise ValueError("budget_limit")
    monkeypatch.setattr(access, "credential", lambda: "test-token")
    monkeypatch.setattr(access, "request", deny)
    r = run_job(tmp_path)
    assert r["model"] == "local" and r["model_calls"] == 0 and "ai_notes" not in r
    assert "AI budget is used up" in r["notice"] and r["quality"]["reasons"][0] == r["notice"]
    assert "blocked" not in r["nodes"].values() and not r["quality"]["passed"]


def test_create_user_arguments(monkeypatch):
    def mock(op, **kw):
        assert op == "create"
        assert kw == dict(name="ahmed",quota=5,budget=.02,admin=True)
        return {"token":"example-only"}
    monkeypatch.setattr(admin,"request",mock)
    result = CliRunner().invoke(app,["admin","create-user","ahmed","--limit","5"])
    assert result.exit_code == 0 and "example-only" in result.output


def test_reject_malformed_token():
    with pytest.raises(ValueError,match="invalid_token"):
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


@pytest.mark.parametrize("stop", ["review", "repair", "judge"])
def test_worker_limit_preserves_independent_work(tmp_path, monkeypatch, stop):
    from io import BytesIO
    from urllib.error import HTTPError

    trace = []
    class Gateway:
        def open(self, req, **kwargs):
            stage = json.loads(req.data)["stage"]
            trace.append(stage)
            if stage == stop:
                raise HTTPError(req.full_url, 546, "worker limit", {}, BytesIO(b"{}"))
            if stop == "review" and stage == "judge":
                raise HTTPError(req.full_url, 403, "busy", {}, BytesIO(b'{"error":"busy"}'))
            return BytesIO(json.dumps(dict(content='{"files":{}}', cost=.0001, tokens=1)).encode())

    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path / "home"))
    monkeypatch.setattr(access, "credential", lambda: "iso_usr_" + "0"*64)
    monkeypatch.setattr(access, "build_opener", lambda *a: Gateway())
    r = run_job(tmp_path)
    assert r["status"] == "needs_review" and not r["quality"]["passed"]
    assert r["usage_unconfirmed"] and not r["changes"] and trace.count(stop)==1
    assert r["nodes"][stop] == "blocked" and "not sent again" in r["events"][-1]["message"]
    assert {"performance","architecture","security"} <= r["ai_notes"].keys()
    assert r["checks"]["after"] and "judge" in trace
    if stop == "review":
        assert "repair" not in trace and "tests" not in trace


def test_long_wait_recovers_only_by_polling(monkeypatch):
    from islam_space_orchestrator.hosted import Hosted
    elapsed, calls = [], []
    ticket = "a"*36
    def gateway(op, **kwargs):
        calls.append(op)
        if op == "infer":
            return {"pending":ticket}
        assert kwargs == {"token":"fixture", "ticket":ticket}
        if len(calls) in (3, 8):
            raise access.InferenceError("worker_limit", {})
        if sum(elapsed) < 1000:
            return {"pending":ticket}
        return {"content":"review ok", "tokens":10, "cost":.0001}
    monkeypatch.setattr(access, "credential", lambda: "fixture")
    monkeypatch.setattr(access, "request", gateway)
    monkeypatch.setattr(access.time, "sleep", elapsed.append)
    ai = Hosted(dict(model_calls=0,findings=[],goal="review"))
    ai.ask("review", {"main.py":"x=1"})
    assert calls.count("infer")==1 and set(calls[1:])=={"poll"}
    assert ai.run["model_calls"]==1 and ai.run["ai_notes"]["review"]=="review ok"


def test_poll_respects_explicit_cancel(monkeypatch):
    def cancel():
        raise RuntimeError("cancelled")
    monkeypatch.setattr(access, "request", lambda *a,**kw: pytest.fail("unexpected request"))
    with pytest.raises(RuntimeError, match="cancelled"):
        access.wait_for_result({"pending":"b"*36}, "fixture", cancel)
