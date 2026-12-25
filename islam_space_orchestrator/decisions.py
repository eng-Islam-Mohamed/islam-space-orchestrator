"""Operator-confirmed local decisions and deterministic planning."""

from .store import now, new_id, Conflict
from .plans import compile_plan
from .hosted import SECRET, SENSITIVE
from .sources import safe_name
import json
from datetime import datetime, timezone


def records(db, pid, kind):
    return [
        json.loads(r[0])
        for r in db.execute(
            "select data from journal where project=? and kind=? order by rowid desc",
            (pid, kind),
        )
    ]


def remember(store, pid, op="list", text="", key="", kind="rule", expires=""):
    store.project(pid)
    with store.connection(write=True) as db:
        if op not in {"list", "add", "edit", "pin", "forget"}:
            raise ValueError("Use list, add, edit, pin or forget.")
        items = records(db, pid, "memory")
        if op == "list":
            return items
        old = next((i for i in items if i["id"] == key), None)
        if op != "add" and not old:
            raise ValueError("This rule was not found.")
        if op == "forget":
            db.execute(
                "delete from journal where project=? and kind='memory' and id=?",
                (pid, key),
            )
            for mission in records(db, pid, "mission"):
                mission["memory"] = [
                    i for i in mission.get("memory", []) if i["id"] != key
                ]
                db.execute(
                    "update journal set data=? where project=? and kind='mission' and id=?",
                    (json.dumps(mission), pid, mission["id"]),
                )
        elif op in ("add", "edit", "pin"):
            if op == "pin":
                item = {**old, "approved": True, "updated": now()}
            else:
                text = text.strip()
                if kind not in {"rule", "protect", "suggestion", "note"}:
                    raise ValueError("Use rule, protect, suggestion or note as the kind.")
                if (
                    not 0 < len(text) <= 400
                    or SECRET.search(text)
                    or SENSITIVE.search(text)
                ):
                    raise ValueError("Write a short rule, without passwords or keys.")
                if kind == "protect":
                    text = safe_name(text.rstrip("/"))
                if expires:
                    try:
                        expiry = datetime.fromisoformat(expires)
                    except ValueError:
                        raise ValueError("Write the day like this: 2030-12-31.") from None
                    if len(expires) == 10:  # Only a day: the rule stays in use until the end of it.
                        expiry = expiry.replace(hour=23, minute=59, second=59)
                    if expiry.tzinfo is None:
                        expiry = expiry.replace(tzinfo=timezone.utc)
                    if expiry <= datetime.now(timezone.utc):
                        raise ValueError("Choose a day in the future.")
                    expires = expiry.astimezone(timezone.utc).isoformat(
                        timespec="milliseconds"
                    )
                item = dict(
                    id=old["id"] if old else new_id(),
                    text=text,
                    kind=kind,
                    approved=kind in ("rule", "protect"),
                    source="operator",
                    updated=now(),
                    expires=expires,
                    revision=(old or {}).get("revision", 0) + 1,
                )
            others = [i for i in items if i["id"] != item["id"]]
            if sum(map(len, guidance([*others, item])["rules"])) > RULE_SPACE:
                raise ValueError(f"The rules of one project can hold {RULE_SPACE:,} characters together. Remove or shorten a rule first.")
            db.execute(
                "insert or replace into journal values(?,?,?,?)",
                (pid, "memory", item["id"], json.dumps(item)),
            )
        else:
            raise ValueError("Expected list, add, edit, pin or forget.")
        return records(db, pid, "memory")


def active(items):
    return [
        i for i in items if i["approved"] and (not i["expires"] or i["expires"] > now())
    ]


RULE_SPACE = 3000  # Characters of rules that fit in every AI request next to the source.


def guidance(items):
    """What the agents get from the project's rules: instructions to follow and paths they must leave alone."""
    current = active(items)
    return {"rules": [i["text"] for i in current if i["kind"] in ("rule", "suggestion")],
            "protected": [i["text"] for i in current if i["kind"] == "protect"]}


def guarded(path, protected):
    """True when this path is a protected file, or is inside a protected folder."""
    name = path.casefold()
    return any(name == item.casefold() or name.startswith(item.casefold() + "/") for item in protected)


def protect(db, pid, paths):
    protected = guidance(records(db, pid, "memory"))["protected"]
    if blocked := next((p for p in paths if guarded(p, protected)), None):
        raise Conflict(f"Protected path: {blocked}. Remove its protection in Project rules before changing it.")


def propose(store, pid, goal, hosted=False):
    from .knowledge import graph

    project = store.project(pid)
    g = graph(store, project)
    if not goal.strip() or len(goal) > 1200 or SECRET.search(goal):
        raise ValueError("Write a short goal, without passwords or keys.")
    q = goal.casefold()
    choices = [
        (
            ("document", "توثيق", "readme"),
            "architecture,review",
            "Map dependencies and review public interfaces.",
        ),
        (
            ("performance", "slow", "latency", "بطء", "أداء", "تأخر"),
            "architecture,performance",
            "Trace dependencies and measure likely hot paths.",
        ),
        (("test", "اختبار"), "review,tests", "Review behavior before proposing tests."),
        (
            ("security", "أمان", "أمن"),
            "security,architecture",
            "Review defensive configuration and component boundaries.",
        ),
    ]
    agents, reason = next(
        ((a, r) for words, a, r in choices if any(w in q for w in words)),
        ("", "Review, propose changes and verify before applying."),
    )
    import re
    import shutil
    from .runners import available_checks
    from . import analysis

    terms = set(re.findall(r"[\w]+", q))
    if any(t in q for t in ("الدفع", "دفع")):
        terms.update(("payment", "checkout"))
    if "إشعار" in q:
        terms.add("notification")
    names = {
        n["id"]: (n["id"] + " " + " ".join(s["name"] for s in n["symbols"])).casefold()
        for n in g["nodes"]
    }
    scores = {
        p: sum(10 for t in terms if len(t) > 2 and t in text)
        for p, text in names.items()
    }
    if "performance" in agents:
        for warning in analysis.findings(project["files"], "performance"):
            scores[warning["path"]] += 4
        agents += ",repair,tests"
    direct = scores.copy()
    for edge in g["edges"]:
        a, b = edge["source"], edge["target"]
        if direct[a]:
            scores[b] = max(scores[b], 3)
        if direct[b]:
            scores[a] = max(scores[a], 2)
    focus = sorted(names, key=lambda path: (-scores[path], path))
    selected = compile_plan(agents=agents, hosted=hosted)
    if "performance" in agents:
        for node in selected["nodes"]:
            if node["stage"] in ("repair", "tests"):
                node["when"] = "findings"
    evidence = dict(
        languages=sorted({n["language"] for n in g["nodes"]}),
        files=len(names),
        links=len(g["edges"]),
        cycles=len(g["cycles"]),
        tests=[x[0] for x in available_checks(project["files"])],
        docker_cli=bool(shutil.which("docker")),
        graph_matches=[p for p in focus if scores[p]],
    )
    reasons = dict(
        intake="Freeze the approved revision",
        architecture="Inspect dependency paths",
        review="Check syntax and correctness",
        performance="Look for work that scales with input",
        security="Review existing defensive warnings",
        repair="Propose a diff, never write originals",
        tests="Prepare regression checks",
        verify="Compare baseline against candidate",
        judge="Independent hosted review when enabled",
    )
    return dict(
        project_id=pid,
        version=project["version"],
        goal=goal,
        plan=selected,
        reason=reason,
        focus=focus,
        evidence=evidence,
        stage_reasons={
            node["stage"]: reasons[node["stage"]] for node in selected["nodes"]
        },
        memory=active(remember(store, pid))[:8],
        cost=None if hosted else 0,
        warnings=["Eligible source will leave this device in paid batches. Cost unknown."]
        if hosted
        else ["No remote requests."],
    )
