import json
import pytest
from islam_space_orchestrator import access, admin
from islam_space_orchestrator.missions import transact
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.store import Conflict


@pytest.fixture
def cloud(tmp_path, monkeypatch):
    e = Engine(tmp_path, False)
    pid = e.store.add_project("Order", "editor", {"a.py": "n=0"}, "example")["id"]
    stages = []
    responses = dict(
        planner=dict(
            agents=["review", "repair", "tests", "judge"],
            focus=["a.py"],
            outputs=["tests/test_a.py"],
            reason="Check count",
            criteria="positive totals",
        ),
        implement={"files": {"a.py": "n=1"}},
        tests={"files": {"tests/test_a.py": "assert True"}},
    )

    def infer(op, **kw):
        assert op == "infer"
        stages.append((kw["stage"], kw["job"]))
        return dict(
            content=json.dumps(responses.get(kw["stage"], "OK")), cost=0.00001, tokens=1
        )

    monkeypatch.setattr(access, "credential", lambda: "test")
    monkeypatch.setattr(access, "request", infer)
    yield e, pid, responses, stages
    e.executor.shutdown()


def create(e, pid):
    return transact(
        e, pid, "create", goal="increment n", recipe="autonomous", model=True
    )


def test_ai_approval_and_scope(cloud):
    e, pid, data, trace = cloud
    m = create(e, pid)
    assert len(trace) == 1 and not e.store.overview()["runs"]
    run = transact(e, pid, "approve", m["id"])["run_id"]
    e.executor.shutdown()
    assert transact(e, pid, "resume", m["id"])["actual_cost"] == pytest.approx(0.00005)
    assert [x for x, _ in trace] == ["planner", "review", "implement", "tests", "judge"]
    assert len(set(j for _, j in trace)) == 1
    assert e.store.project(pid)["files"] == {"a.py": "n=0"}
    e.store.apply(run)
    assert e.store.project(pid)["files"]["a.py"] == "n=1"
    e.store.rollback(run)
    assert e.store.project(pid)["files"] == {"a.py": "n=0"}
    with pytest.raises(Conflict):
        transact(e, pid, "approve", m["id"])


@pytest.mark.parametrize(
    "bad",
    [
        {"focus": ["outside.py"]},
        {"budget": 2},
        {"outputs": ["../bad.py"]},
        {"agents": ["review", "exec", "tests", "judge"]},
        {"outputs": []},
    ],
)
def test_bad_advice(cloud, bad):
    e, pid, data, trace = cloud
    data["planner"].update(bad)
    with pytest.raises(ValueError):
        create(e, pid)
    assert len(trace) == 1 and not e.store.overview()["runs"]


def test_unapproved_file(cloud):
    e, pid, data, trace = cloud
    m = create(e, pid)
    data["implement"]["files"]["other.py"] = "n=1"
    run = transact(e, pid, "approve", m["id"])["run_id"]
    e.executor.shutdown()
    assert e.store.run(run)["status"] == "failed"
    with pytest.raises(Conflict):
        e.store.apply(run)


def test_reject_does_not_send_source_again(cloud):
    e, pid, data, trace = cloud
    with pytest.raises(ValueError):
        transact(e, pid, "create", goal="edit", recipe="autonomous")
    assert not trace
    m = create(e, pid)
    transact(e, pid, "reject", m["id"])
    with pytest.raises(Conflict):
        transact(e, pid, "approve", m["id"])
    assert len(trace) == 1


def test_policy_command(monkeypatch):
    calls = []

    def gateway(op, **kw):
        calls.append((op, kw))
        return {"users": [{"name": "buyer"}]}

    monkeypatch.setattr(admin, "control", gateway)
    admin.policy("buyer", "monthly", "30")
    assert calls[0] == ("monthly", {"name": "buyer", "value": 30})
    with pytest.raises(ValueError):
        admin.policy("buyer", "rotate", "")
