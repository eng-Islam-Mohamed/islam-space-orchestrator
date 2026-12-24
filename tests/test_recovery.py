import pytest
from islam_space_orchestrator.engine import Engine
from islam_space_orchestrator.missions import transact
from islam_space_orchestrator.store import state_directory
from islam_space_orchestrator import admin, access, plans
from islam_space_orchestrator.decisions import remember
from islam_space_orchestrator.knowledge import graph


def test_reopen_paused(tmp_path):
    e = Engine(tmp_path, seed=False)
    pid = e.store.add_project("Project", "editor", {"a.py": "x=2"}, "demo")["id"]
    rec = transact(e, pid, "create", goal="inventory", recipe="inventory", pause=True)
    run = transact(e, pid, "approve", rec["id"])["run_id"]
    e.executor.shutdown()
    assert e.store.run(run)["status"] == "paused"
    other = Engine(tmp_path, seed=False)
    assert transact(other, pid, "resume", rec["id"])["status"] == "review"
    assert transact(other, pid, "resume", rec["id"])["status"] == "review"
    assert len(other.store.overview()["runs"]) == 1
    assert other.store.run(run)["changes"][0]["path"] == "WORKSPACE.md"
    other.executor.shutdown()


def test_memory_profiles(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    roots = []
    for name in ("", "alice", "bob"):
        admin.switch_profile(name)
        e = Engine(state_directory(), seed=False)
        roots.append(e.store.database)
        e.store.add_project(
            "Same", "editor", {"a.py": "x=3"}, "demo", identifier="stable"
        )
        assert not remember(e.store, "stable")
        remember(e.store, "stable", "add", name or "guest")
        e.executor.shutdown()
    assert len(set(roots)) == 3
    admin.switch_profile("alice")
    e = Engine(state_directory(), seed=False)
    assert remember(e.store, "stable")[0]["text"] == "alice"
    admin.switch_profile("bob")
    with pytest.raises(ValueError, match="another window"):
        e.start("stable", "review", "", False, False)
    e.executor.shutdown()


def test_conflicting_profiles_and_account_events(tmp_path, monkeypatch):
    monkeypatch.setenv("ISLAM_ORCHESTRATOR_HOME", str(tmp_path))
    record = {}
    monkeypatch.setattr(
        admin, "credential", lambda slot, value=None: record.get(slot) if value is None else record.update({slot: value})
    )
    monkeypatch.setattr(
        admin, "request", lambda *a, **k: dict(name="user", used=5, quota=20)
    )
    monkeypatch.setattr(admin.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(admin.getpass, "getpass", lambda *a: "iso_usr_fixture")
    admin.login()
    p = state_directory()
    assert p.name == "user"
    admin.logout()
    assert state_directory() == tmp_path and record["user"] == ""
    monkeypatch.setattr(admin.getpass, "getpass", lambda *a: "iso_usr_replacement")
    admin.login()
    assert state_directory() == p


def test_plan_merge_and_graphify(tmp_path):
    e = Engine(tmp_path, seed=False)
    p = e.store.add_project("Test", "editor", {"a.py": "x=1"}, "test")
    g = graph(
        e.store,
        p,
        dict(
            nodes=[
                dict(source_file="a.py", _origin="ast", source_location="L1", label="x")
            ]
        ),
    )
    assert g["nodes"][0]["symbols"][0]["source"] == "Graphify"
    assert not graph(e.store, p)["nodes"][0]["symbols"]
    e.executor.shutdown()


def test_mission_stops_at_budget(tmp_path, monkeypatch):
    e = Engine(tmp_path, seed=False)
    p = e.store.add_project("Test", "editor", {"x.py": "x=1"}, "test")
    calls = []
    monkeypatch.setattr(access, "credential", lambda: "fixture")

    def gateway(op, **kwargs):
        if op == "infer":  # Asking for the state of the account costs nothing.
            calls.append(1)
        raise ValueError("budget_limit")

    monkeypatch.setattr(access, "request", gateway)
    mission = transact(e, p["id"], "create", goal="performance", model=True)
    transact(e, p["id"], "approve", mission["id"])
    e.executor.shutdown()
    for _ in range(2):
        assert transact(e, p["id"], "resume", mission["id"])["status"] in {"failed", "review", "needs_review"}
    assert calls == [1]


def test_fixed_plan_and_bad_metadata():
    for mode in (
        "repair",
        "security",
        "architecture",
        "tests",
        "performance",
        "review",
    ):
        assert plans.compile_plan(mode)["nodes"][0]["stage"] == "intake"
    with pytest.raises(ValueError):
        plans.validate({"schema_version": 1, "nodes": [], "command": "x"})
