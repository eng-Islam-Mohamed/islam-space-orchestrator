import json
import threading
import pytest
from starlette.testclient import TestClient
from typer.testing import CliRunner
from islam_space_orchestrator import plans, analysis, access
from islam_space_orchestrator.api import web_app
from islam_space_orchestrator.cli import app
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.store import Conflict
from islam_space_orchestrator.knowledge import graph, explore
from islam_space_orchestrator.decisions import remember, propose
from islam_space_orchestrator.missions import transact, NOTIFICATIONS
from islam_space_orchestrator.operator_ui import operator_app


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    monkeypatch.setattr(
        access, "request", lambda *a, **k: pytest.fail("Unexpected network")
    )
    engine = Engine(tmp_path, seed=False)
    p = engine.store.add_project(
        "Shop",
        "editor",
        {
            "price.py": "def cost():\n    return 10\n",
            "payment.py": "from price import cost\ncost()",
        },
        "test",
    )
    yield engine, p["id"]
    engine.executor.shutdown()


def command(*args):
    return CliRunner().invoke(app, ["space", "orchestrator", *args])


def test_cli_and_api_agree(env):
    engine, pid = env
    r = command("run", "--agents", "architecture,performance", "--dry-run")
    assert r.exit_code == 0
    plan = json.loads(r.output)
    with TestClient(web_app(engine)) as c:
        assert c.post("/api/validate", json=plan).json() == plan
        assert (
            c.post(
                "/api/runs",
                json=dict(project_id=pid, agents="architecture,performance"),
            ).json()["plan"]
            == plan
        )
    assert command("run", "--workflow", "repair", "--all").exit_code != 0
    assert command("run", "--agents", "unknown", "--dry-run").exit_code != 0
    assert (
        command("run", "--repo", "missing", "--all", "--model", "--dry-run").exit_code
        == 0
    )


@pytest.mark.parametrize(
    "problem", ["unknown", "duplicate", "cycle", "condition", "ref", "unbounded"]
)
def test_plan_validation(problem):
    p = plans.compile_plan()
    n = p["nodes"][1]
    if problem == "unknown":
        n["stage"] = "invalid"
    if problem == "duplicate":
        n["id"] = "intake"
    if problem == "cycle":
        n["needs"] = ["verify"]
    if problem == "ref":
        n["needs"] = ["missing"]
    if problem == "condition":
        n["when"] = "tests_failed"
    if problem == "unbounded":
        p["max_parallel"] = 50
    with pytest.raises(ValueError):
        plans.validate(p)


def test_conditions():
    assert plans.enabled({"when": "clean"}, [])
    assert plans.enabled({"when": "findings"}, [1])
    assert not plans.enabled({"when": "quality_below"}, [])
    assert plans.enabled({"when": "quality_below"}, [], 0, 79)
    assert not plans.enabled({"when": "tests_failed"}, [], 0)


def test_parallel_barrier(env, monkeypatch):
    engine, pid = env
    fn = analysis.findings
    barrier = threading.Barrier(2)
    threads = set()

    def spy(files, stage):
        if threading.current_thread().name.startswith("iso-review"):
            threads.add(threading.get_ident())
            barrier.wait(4)
        return fn(files, stage)

    monkeypatch.setattr(analysis, "findings", spy)
    run = engine.start(
        pid,
        "review",
        "",
        False,
        False,
        background=False,
        plan=plans.compile_plan(agents="review,performance"),
    )
    assert len(threads) == 2 and run["status"] == "completed"
    assert [e["seq"] for e in run["events"]] == list(range(1, len(run["events"]) + 1))
    assert [e["stage"] for e in run["events"] if e["status"] == "completed"] == [
        "intake",
        "review",
        "performance",
        "verify",
    ]


def test_cancel(env, monkeypatch):
    e, pid = env
    ready, stop = threading.Event(), threading.Event()

    def delayed(*a):
        ready.set()
        stop.wait(3)
        return []

    monkeypatch.setattr(analysis, "findings", delayed)
    r = e.start(pid, "repair", "", False, False)
    assert ready.wait(3)
    e.cancel(r["id"])
    stop.set()
    e.executor.shutdown()
    assert e.store.run(r["id"])["status"] == "cancelled"


def test_graph_updates(env):
    e, pid = env
    s = e.store
    g = graph(s, s.project(pid))
    assert explore(g, "price.py")["impact"] == [["price.py", "payment.py"]]
    assert explore(g, query="cost")["focus"]["id"] == "price.py"
    p = s.edit_project(pid, 1, {"payment.py": "from price import cost\ncost()"})
    assert not graph(s, p)["edges"]
    assert graph(s, p) == graph(s, p)
    p = s.edit_project(pid, 2, {"a.py": "import b\nobj.f()", "b.py": "import a"})
    g = graph(s, p)
    assert g["cycles"] and g["nodes"][0]["unresolved"]


@pytest.mark.parametrize(
    "path,src",
    [
        ("a.js", "function main() {}"),
        ("a.ts", "class main {}"),
        ("Main.java", "class main {}"),
        ("main.c", "int main() {return 0;}"),
        ("a.py", "def main(): pass"),
    ],
)
def test_symbols(env, path, src):
    e, pid = env
    assert (
        graph(e.store, e.store.edit_project(pid, 1, {path: src}))["nodes"][0][
            "symbols"
        ][0]["name"]
        == "main"
    )


def test_plan_and_memory(env):
    e, pid = env
    s = e.store
    a = propose(s, pid, "documentation")
    b = propose(s, pid, "performance")
    assert a["plan"] != b["plan"] and not s.overview()["runs"]
    rule = remember(s, pid, "add", "payment.py", kind="protect")[0]
    with pytest.raises(Conflict):
        s.edit_project(pid, 1, {"price.py": "a=3"})
    assert rule in propose(s, pid, "docs")["memory"]
    other = s.add_project("Else", "editor", {"a.py": "x=1"}, "test")
    assert not remember(s, other["id"])
    remember(s, pid, "forget", key=rule["id"])
    assert not propose(s, pid, "docs")["memory"]


def test_mission(env):
    e, pid = env
    s = e.store
    rec = transact(e, pid, "create", goal="notifications", recipe="notifications")
    assert not s.overview()["runs"]
    transact(e, pid, "approve", rec["id"])
    e.executor.shutdown()
    result = transact(e, pid, "resume", rec["id"])
    assert result["status"] == "review"
    with pytest.raises(Conflict):
        transact(e, pid, "approve", rec["id"])
    run_id = result["run_id"]
    assert len(s.run(run_id)["changes"]) == 3
    before = s.project(pid)["files"]
    rule = remember(s, pid, "add", "notifications.py", kind="protect")[0]
    with pytest.raises(Conflict):
        s.apply(run_id)
    remember(s, pid, "forget", key=rule["id"])
    s.apply(run_id)
    assert s.project(pid)["files"]["payment.py"] == before["payment.py"]
    s.rollback(run_id)
    assert s.project(pid)["files"] == before


def test_inbox_fixture_only():
    # Only the fixed, reviewed template, never any workspace content.
    namespace = {}
    exec(compile(NOTIFICATIONS, "inbox_fixture", "exec"), namespace)
    box = namespace["Inbox"]()
    box.send("alex", "hello")
    assert box.read("alex") == ("hello",) and not box.read("sam")


def test_rejection_and_conflict(env):
    e, pid = env
    r = transact(e, pid, "create", goal="document")
    transact(e, pid, "reject", r["id"])
    with pytest.raises(Conflict):
        transact(e, pid, "approve", r["id"])
    r = transact(e, pid, "create", goal="performance")
    e.store.edit_project(pid, 1, {"a.py": "a=3"})
    with pytest.raises(Conflict):
        transact(e, pid, "approve", r["id"])
    assert not e.store.overview()["runs"]


def test_operator():
    called = []

    def fake(op, **kw):
        called.append((op, kw))
        return {}

    origin = "http://127.0.0.1:9041"
    with TestClient(operator_app(9041, "pair", fake), base_url=origin) as c:

        def post(op, **args):
            return c.post("/control", json=dict(op=op, **args))

        assert post("users").status_code == 403
        c.headers.update({"x-operator": "pair", "origin": "http://example.com"})
        assert post("users").status_code == 403
        c.headers.update({"origin": origin})
        assert post("create").status_code == 400
        assert post("approve", name="ahmed", value=20).status_code == 200
        assert post("limit", name="ahmed", value=30).status_code == 200
        assert len(called) == 2
        post("lock")
        assert post("users").status_code == 403


def test_editor(env):
    data = json.dumps(
        {"version": 1, "workflow": "repair", "files": {"مثال.py": "def f()\n    pass"}}
    )
    r = CliRunner().invoke(app, ["space", "orchestrator", "editor"], input=data)
    assert json.loads(r.output)["run"]["changes"][0]["path"] == "مثال.py"
