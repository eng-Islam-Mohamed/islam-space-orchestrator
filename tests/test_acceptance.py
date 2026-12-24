import secrets
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import pytest
from islam_space_orchestrator.local_control import Ledger, run_local
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.knowledge import graph
from islam_space_orchestrator.missions import transact
from islam_space_orchestrator.store import Conflict
from islam_space_orchestrator.decisions import propose


def account(root, clock):
    ledger = Ledger(root, clock)
    admin = partial(ledger.admin, ledger.init())
    token = admin("invite", "test")["token"]
    device = secrets.token_hex(16)
    with pytest.raises(ValueError):
        ledger.admin(token, "users")
    with pytest.raises(ValueError):
        ledger.user(token, device, "open")
    admin("approve", "test", 20)
    ledger.user(token, device, "open")
    return admin, ledger, token, device


def test_real_access(tmp_path):
    admin, l, t, d = account(tmp_path, lambda: datetime.now(timezone.utc))
    with pytest.raises(ValueError):
        l.user(t, "a" * 32, "open")
    for i in range(5):
        assert run_local(l, t, d, "examples/shop")["status"] == "completed"
    admin("limit", "test", 30)
    assert l.user(t, d, "usage")["used"] == 5
    l.user(t, d, "logout")
    assert l.user(t, d, "open")["used"] == 5
    new = admin("rotate", "test")["token"]
    with pytest.raises(ValueError):
        l.user(t, d, "open")
    assert l.user(new, d, "open")["used"] == 5
    admin("disconnect", "test")
    with pytest.raises(ValueError):
        l.user(new, d, "usage")
    admin("revoke", "test")
    with pytest.raises(ValueError):
        l.user(new, d, "open")


def test_concurrent_ceiling(tmp_path):
    now = datetime(2027, 1, 31, 23, 59, 59, tzinfo=timezone.utc)
    admin, l, t, d = account(tmp_path, lambda: now)

    def reserve(i):
        try:
            l.user(t, d, "reserve", str(i) * 32, 11000)
        except ValueError:
            return 0
        return 1

    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(reserve, [1, 2])) == 1
    now += timedelta(seconds=1)
    assert l.user(t, d, "usage")["used"] == 0
    admin("monthly", "test", 0)
    assert not reserve(3)
    admin("monthly", "test", "unlimited")
    assert reserve(3)
    admin("lifetime", "test", 2)
    now += timedelta(days=1)
    assert not reserve(4)
    admin("expiry", "test", (now + timedelta(seconds=10)).isoformat())
    l.user(t, d, "open")
    now += timedelta(seconds=10)
    with pytest.raises(ValueError):
        l.user(t, d, "usage")


@pytest.mark.parametrize(
    "path,text",
    [
        ("a.c", "// int fake(){}\nint real(void){return real();}"),
        ("a.java", "class A { int real(){return real();} }"),
        ("a.js", "/*function fake(){}*/ const real=()=>real();"),
        ("a.ts", "function real():void{real()}"),
        ("a.tsx", "function real(){real();return <div/>}"),
        ("a.py", "def real():return real()"),
    ],
)
def test_graph_languages(tmp_path, path, text):
    e = Engine(tmp_path, False)
    g = graph(e.store, dict(id="p", version=1, files={path: text}))
    assert any(x["name"] == "real" for x in g["edges"])
    assert g["relations"] and not any(
        s["name"] == "fake" for s in g["nodes"][0]["symbols"]
    )
    assert all(s["source"] in ("ast", "tree-sitter") for s in g["nodes"][0]["symbols"])


def test_reindex_and_ambiguity(tmp_path):
    e = Engine(tmp_path, False)
    p = dict(
        id="p",
        version=1,
        files={
            "a.py": "import b\nimport c\nf()\nobj.g()",
            "b.py": "def f():pass",
            "c.py": "def f():pass",
        },
    )
    assert len(graph(e.store, p)["nodes"][0]["unresolved"]) == 2
    del p["files"]["b.py"]
    assert graph(e.store, p) == graph(e.store, dict(p, id="clean"))


def test_replan_and_discard(tmp_path):
    e = Engine(tmp_path, False)
    p = e.store.add_project(
        "Shop",
        "editor",
        {"checkout.py": "import payment\n# TODO test", "payment.py": "x=2"},
        "local",
    )["id"]
    a = propose(e.store, p, "صفحة الدفع تتأخر")
    assert "payment.py" in a["focus"] and a["evidence"]["links"] == 1
    m = transact(e, p, "create", goal="document checkout")
    k = m["id"]
    transact(e, p, "approve", k)
    e.executor.shutdown()
    e = Engine(tmp_path, False)
    assert transact(e, p, "resume", k)["status"] == "review"
    assert transact(e, p, "replan", k)["delta"]["added"]
    assert len(e.store.overview()["runs"]) == 1
    transact(e, p, "reject", k)
    k = transact(e, p, "create", goal="inventory", recipe="inventory")["id"]
    r = transact(e, p, "approve", k)["run_id"]
    e.executor.shutdown()
    transact(e, p, "resume", k)
    transact(e, p, "discard", k)
    with pytest.raises(Conflict):
        e.store.apply(r)


def test_disconnect_one_device(tmp_path):
    admin, l, t, d = account(tmp_path, lambda: datetime.now(timezone.utc))
    admin("devices", "test", 2)
    one = l.user(t, d, "open")["labels"][0]
    other = secrets.token_hex(16)
    l.user(t, other, "open")
    admin("end-session", "test", one)
    with pytest.raises(ValueError):
        l.user(t, d, "usage")
    assert l.user(t, other, "usage")["sessions"] == 1


def test_block_and_ceiling(tmp_path, monkeypatch):
    from islam_space_orchestrator import access

    e = Engine(tmp_path, False)
    p = e.store.add_project("Demo", "editor", {"example.py": "x=1"}, "local")["id"]
    assert transact(e, p, "create", goal="build a website")["status"] == "blocked"
    monkeypatch.setattr(access, "credential", lambda: "fixture")
    monkeypatch.setattr(
        access, "request", lambda *a, **kw: pytest.fail("Unexpected network")
    )
    k = transact(e, p, "create", goal="performance", model=True, calls=0)["id"]
    r = transact(e, p, "approve", k)["run_id"]
    e.executor.shutdown()
    # The ceiling stops paid calls; local results are kept for review instead of a bare failure.
    assert e.store.run(r)["status"] == "needs_review"
    assert any("request limit" in reason for reason in e.store.run(r)["quality"]["reasons"])
    assert e.store.run(r)["model_calls"] == 0
