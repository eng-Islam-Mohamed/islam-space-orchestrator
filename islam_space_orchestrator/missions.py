"""Durable approvals. Never replay an ambiguous external job."""

import json
from .store import now, new_id, Conflict
from .decisions import records, propose
from .plans import validate

NOTIFICATIONS = '''"""In-process notifications. The caller supplies the authenticated user ID."""
from collections import defaultdict
from threading import Lock

class Inbox:
    def __init__(self):
        self._items = defaultdict(list)
        self._lock = Lock()

    def send(self, user, message):
        if not user or not isinstance(message, str) or not message.strip():
            raise ValueError("Provide a recipient and message")
        with self._lock:
            self._items[user].append(message)

    def read(self, user):
        with self._lock:
            return tuple(self._items.get(user, ()))
'''
SUITE = """import unittest
from notifications import Inbox

class NotificationTests(unittest.TestCase):
    def test_separate_users(self):
        inbox = Inbox()
        inbox.send("buyer", "Order received")
        self.assertEqual(inbox.read("buyer"), ("Order received",))
        self.assertEqual(inbox.read("other"), ())
"""


def recipe_files(recipe, files):
    if recipe == "notifications":
        return {
            "notifications.py": NOTIFICATIONS,
            "tests/test_notifications.py": SUITE,
            "NOTIFICATIONS.md": "# In-memory inbox\nInstantiate Inbox once. Call send(user, message) and read(user). Authenticate before use. No persistence or network.\n",
        }
    if recipe == "inventory":
        return {
            "WORKSPACE.md": "# Source inventory\n\n"
            + "\n".join("- " + p for p in sorted(files))
        }
    return {}


def active_policies(store, pid):
    from .decisions import active, remember

    return active(remember(store, pid))


def transact(
    engine,
    pid,
    op="list",
    key="",
    goal="",
    model=False,
    tests=False,
    recipe="analysis",
    plan=None,
    pause=False,
    seconds=None,
    calls=None,
):
    store = engine.store
    p = store.project(pid)

    def save(db, item, status):
        item["status"] = status
        item["history"].append(dict(at=now(), action=status))
        db.execute(
            "insert or replace into journal values(?,?,?,?)",
            (pid, "mission", item["id"], json.dumps(item)),
        )

    if (
        (seconds is not None and (type(seconds) != int or seconds < 1))
        or (calls is not None and (type(calls) != int or calls < 0))
    ):
        raise ValueError("Give the time limit as a number above 0, and the request limit as 0 or more. Leave them empty for no limit.")
    if op == "create":
        if recipe not in ("analysis", "notifications", "inventory", "autonomous"):
            raise ValueError("Choose what to build from the list.")
        if recipe == "autonomous" and not model:
            raise ValueError("Building from a description needs AI. Turn AI on, or add --model to the command.")
        if recipe not in ("analysis", "autonomous") and model:
            raise ValueError("Templates are free and run without AI. Turn AI off for this plan.")
        if pause and model:
            raise ValueError("Pausing before the check works only without AI.")
        item = propose(store, pid, goal, model)
        item["pause"] = pause
        if (
            recipe == "analysis"
            and not model
            and any(
                trigger in goal.casefold()
                for trigger in (
                    "build a ",
                    "implement a ",
                    "add a new ",
                    "أنشئ تطبيق",
                    "ابن تطبيق",
                    "أنشئ موقع",
                )
            )
        ):
            item.update(
                id=new_id(),
                history=[],
                recipe=recipe,
                outputs=[],
                scope="No execution",
                reason="Unsupported generation goal. Choose a supported recipe or an analysis goal.",
                tests=False,
                replans=0,
            )
            with store.connection(True) as db:
                save(db, item, "blocked")
            return item
        extra = recipe_files(recipe, p["files"])
        if {s.casefold() for s in extra} & {s.casefold() for s in p["files"]}:
            raise Conflict("Recipe output already exists.")
        if recipe not in ("analysis", "autonomous"):
            from .plans import compile_plan

            item["plan"] = compile_plan("review")
            item["reason"] = (
                "Generate the selected local template and review the snapshot."
            )
        item.update(
            limits={"seconds": seconds, "calls": calls if model else 0},
            protected=[
                i["text"] for i in active_policies(store, pid) if i["kind"] == "protect"
            ],
            id=new_id(),
            recipe=recipe,
            tests=tests,
            outputs=list(extra),
            history=[],
            replans=0,
            scope="Snapshot only",
            criteria="Compare baseline and candidate. Review tests before applying.",
        )
        if recipe == "autonomous":
            from .intelligence import propose_ai

            propose_ai(store, p, item, calls)
        with store.connection(True) as db:
            save(db, item, "awaiting_approval")
        return item
    if op == "resume":
        with store.connection() as db:
            previous = next(
                (m for m in records(db, pid, "mission") if m["id"] == key), None
            )
        if previous and previous.get("run_id"):
            try:
                r = store.run(previous["run_id"])
            except KeyError:
                raise Conflict("Unconfirmed dispatch. No automatic replay.") from None
            if r["status"] == "paused":
                engine.resume_candidate(r["id"])
    with store.connection(True) as db:
        items = records(db, pid, "mission")
        if op == "list":
            return items
        item = next((i for i in items if i["id"] == key), None)
        if not item:
            raise ValueError("This plan was not found.")
        if op == "discard" and item["status"] == "review":
            r = store.read(db, "runs", item["run_id"])
            if r.get("application", {}).get("active") or r["status"] != "completed":
                raise Conflict("Only an unapplied candidate can be discarded.")
            r["status"] = "discarded"
            store.write(db, "runs", r)
            save(db, item, "discarded")
            return item
        if op == "replan" and item["status"] == "review" and not item["replans"]:
            r = store.read(db, "runs", item["run_id"])
            if (
                p["version"] != item["version"]
                or item["plan"]["mode"] != "local"
                or item["recipe"] != "analysis"
            ):
                raise Conflict("Replanning requires an unchanged local analysis.")
            if not r["findings"]:
                raise Conflict("No new findings to replan from.")
            from .plans import compile_plan

            before = [n["stage"] for n in item["plan"]["nodes"]]
            after = compile_plan()
            changed = [n["stage"] for n in after["nodes"] if n["stage"] not in before]
            if not changed:
                raise Conflict("All stages already selected.")
            item.update(
                plan=after,
                previous_run=item.pop("run_id"),
                replans=1,
                reason=f"{len(r['findings'])} findings. Additional stages for approval: "
                + ", ".join(changed),
                delta={"added": changed, "previous": before},
            )
            save(db, item, "awaiting_approval")
            return item
        if op == "reject" and item["status"] == "awaiting_approval":
            save(db, item, "rejected")
            return item
        if item["status"] == "awaiting_approval" and op in ("edit", "approve"):
            p = store.read(db, "projects", pid)
            if p["version"] != item["version"]:
                raise Conflict("Snapshot changed. Create a new mission.")
            if op == "edit":
                if item["replans"] >= 1:
                    raise Conflict("Create a new mission to replan again.")
                old = item["plan"]
                item["plan"] = validate(plan, old["mode"] == "hosted")
                if item.get("planner"):
                    stages = {n["stage"] for n in item["plan"]["nodes"]}
                    if (
                        not {"repair", "tests", "judge"} <= stages
                        or (item["limits"]["calls"] is not None and len(stages) - 1 > item["limits"]["calls"])
                        or any(
                            n["when"] != "always"
                            for n in item["plan"]["nodes"]
                            if n["stage"] in {"repair", "tests", "judge"}
                        )
                    ):
                        raise ValueError(
                            "Keep required stages and stay within the request ceiling."
                        )
                item["delta"] = {"before": old, "after": item["plan"]}
                item["replans"] += 1
                save(db, item, "awaiting_approval")
                return item
            from .decisions import active

            if item["memory"] != active(records(db, pid, "memory"))[:8]:
                raise Conflict("Decisions changed. Create a new mission.")
            from .decisions import protect

            protect(db, pid, item["outputs"])
            item["run_id"] = new_id()
            save(db, item, "starting")
        elif op == "resume" and item.get("run_id"):
            try:
                r = store.read(db, "runs", item["run_id"])
            except KeyError:
                raise Conflict(
                    "Unconfirmed launch. Inspect history. No automatic replay."
                ) from None
            if not r.get("finished"):
                if r["id"] not in engine.cancellations:
                    raise Conflict(
                        "Interrupted or external run. Check its evidence before creating another mission."
                    )
                return item
            if item["status"] == "discarded":
                return item
            item.update(
                checkpoints=r.get("checkpoints", []),
                metrics=r.get("metrics", {}),
                actual_cost=r.get("ai_cost", 0),
                calls_used=r.get("model_calls", 0),
            )
            status = "review" if r["status"] == "completed" else r["status"]
            if item["status"] != status:
                save(db, item, status)
            return item
        else:
            raise Conflict("Mission is not awaiting approval.")
    r = engine.start(
        pid,
        "repair",
        item["goal"],
        item["plan"]["mode"] == "hosted",
        item["tests"],
        version=item["version"],
        plan=item["plan"],
        run_id=item["run_id"],
        recipe=item["recipe"],
        pause=item.get("pause", False),
        limits=item.get("limits"),
        focus=item["focus"],
        mission=item if item.get("planner") else None,
    )
    with store.connection(True) as db:
        save(db, item, "running")
    return item
