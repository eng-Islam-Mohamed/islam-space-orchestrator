"""A deterministic review score, independent from generated commentary."""
from collections import Counter
from . import analysis
from .sources import language


def inspect_snapshot(files):
    graph = analysis.project_map(files)
    findings = analysis.architecture(graph)
    for category in ("review", "security", "performance"):
        findings.extend(analysis.findings(files, category))
    return {"findings":findings, "edges":graph["edges"],
            "languages":dict(Counter(language(p) or "Other" for p in files)),
            "lines":sum(len(text.splitlines()) for text in files.values())}


def score(snapshot, checks):
    deductions = sum({"high":20,"medium":7,"low":2}.get(f["severity"],0) for f in snapshot["findings"])
    return max(0,100-deductions-15*sum(c["status"]=="failed" for c in checks))


def evaluate(run, minimum=80):
    after = run["checks"]["after"]
    snapshots = run.get("snapshots")
    reasons = []
    if run["status"] != "completed":
        reasons.append("Run did not complete successfully")
    if not snapshots:
        return {"before":None,"after":None,"minimum":minimum,"passed":False,
                "reasons":reasons + ["Historical run lacks a complete scan. Run again."]}
    first, last = snapshots["before"], snapshots["after"]
    value = score(last,after)
    if value < minimum:
        reasons.append(f"Score below {minimum}")
    if any(f["severity"]=="high" for f in last["findings"]):
        reasons.append("Unresolved high-severity finding")
    if any(c["status"] in {"failed","blocked"} for c in after):
        reasons.append("Failed or blocked verification")
    if not any(c["status"]=="passed" for c in after):
        reasons.append("No successful checks")
    suites = {"Python tests","JavaScript tests","Java Maven tests","C make test"}
    if run["tests_requested"] and not any(c["status"]=="passed" and c["name"] in suites for c in after):
        if any(c["name"] in suites for c in after):
            reasons.append("Requested isolated suite did not pass")
        else:
            reasons.append("This project has no supported test suite. Only syntax checks ran")
    return {"before":score(first,run["checks"]["before"]), "after":value,
            "minimum":minimum,"passed":not reasons,"reasons":reasons}

