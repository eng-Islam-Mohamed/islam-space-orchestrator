"""A deterministic grade, independent from generated commentary, and the plain words that explain a result."""
from collections import Counter
import re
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


PLACE = re.compile(r"[\w./\[\]()@-]*[\w\])]\.\w{1,6}\b")
CLEAN = re.compile(r"\W*(?:no (?:other |further |remaining )?(?:verified|issues|problems|risks)|cannot verify|can't verify|unverified)", re.I)
REVIEWERS = ("review", "security", "performance", "architecture")


def described(run, stages=REVIEWERS):
    """Project files in which the AI agents described a problem. A note that says "no verified issues" names none."""
    paths = [node["id"] for node in run.get("map", {}).get("nodes", [])]
    names = {}
    for path in paths:
        names.setdefault(path.rsplit("/", 1)[-1], []).append(path)
    found = {}
    for stage in stages:
        for part in str(run.get("ai_notes", {}).get(stage, "")).split("\n\n"):
            if CLEAN.match(part):
                continue
            for mention in PLACE.findall(part):
                mention = mention.lstrip("./")
                same = names.get(mention.rsplit("/", 1)[-1], [])
                path = mention if mention in paths else same[0] if len(same) == 1 else None
                if path:
                    found[path] = None
    return list(found)


def remaining(run):
    """Files with problems that the AI agents described and that this run did not try to repair."""
    return described(run) if run.get("ai_notes") and not run.get("changes") else []


def count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"


def evaluate(run, minimum=80):
    after = run["checks"]["after"]
    snapshots = run.get("snapshots")
    reasons = [run["notice"]] if run.get("notice") else []
    if run["status"] != "completed":
        reasons.append(UNFINISHED)
    if not snapshots:
        return {"before":None,"after":None,"minimum":minimum,"passed":False,
                "reasons":reasons + ["This run is from an old version and has no grade. Run it again."]}
    first, last = snapshots["before"], snapshots["after"]
    value = score(last,after)
    if value < minimum:
        reasons.append(f"{LOW} {minimum}")
    if any(f["severity"]=="high" for f in last["findings"]):
        reasons.append(SERIOUS)
    if any(c["status"] in {"failed","blocked"} for c in after):
        reasons.append(FAILED)
    if left := unread(run):
        reasons.append(left)
    suites = {"Python tests","JavaScript tests","Java Maven tests","C make test"}
    if run["tests_requested"] and not any(c["status"]=="passed" and c["name"] in suites for c in after):
        if any(c["name"] in suites for c in after):
            reasons.append("The project's own tests did not pass")
        else:
            reasons.append("This project has no supported test suite. Only syntax checks ran")
    if left := remaining(run):
        reasons.append(f"{DESCRIBED} {count(len(left), 'file')}")
    return {"before":score(first,run["checks"]["before"]), "after":value,
            "minimum":minimum,"passed":not reasons,"reasons":reasons}


UNFINISHED, LOW, SERIOUS = "The run did not finish cleanly", "The grade is below", "A serious problem is still in the code"
FAILED, UNCHECKED, DESCRIBED = "A check failed or could not run", "No automatic check could read this code, so read it yourself before you use it", "The AI agents described problems in"
# Reasons that repeat what the status, the counts or the grade already say.
GENERAL = {UNFINISHED, SERIOUS, FAILED, UNCHECKED,
           # Results saved by versions before 0.7.1.
           "Run did not complete successfully", "Unresolved high-severity finding", "Failed or blocked verification",
           "No successful checks", "No check passed"}


def severities(run, phase="after"):
    return Counter(f["severity"] for f in (run.get("snapshots") or {}).get(phase, {}).get("findings", []))


def attention(run):
    """True when a finished run left something a person should look at. The console, browser and report all ask this."""
    if run["status"] == "needs_review":
        return True
    found = severities(run)
    return run["status"] == "completed" and not run.get("changes") and bool(found["high"] or found["medium"] or remaining(run))


def unread(run):
    """Said when nothing checked the code, for example because the app has no check for its language."""
    return "" if any(c["status"] in {"passed", "failed"} for c in run["checks"]["after"]) else UNCHECKED


def unfixed(run):
    """The serious problems that the changes of this run leave in the code."""
    number = severities(run)["high"] if run.get("changes") else 0
    return f"{count(number, 'serious problem')} {'is' if number == 1 else 'are'} still in the code" if number else ""


def added(before, after):
    """Serious findings that the changes introduce, and those that were already there. Lines move, so titles identify them."""
    was, now = (Counter((f["path"], f["title"]) for f in shot["findings"] if f["severity"] == "high") for shot in (before, after))
    return (now - was).total(), (now & was).total()


def explain(run):
    """Plain words for a run that needs a person: what was found, and whether repairing is the next step."""
    after = (run.get("checks") or {}).get("after") or []
    found, left = severities(run), remaining(run)
    failed = [c for c in after if c["status"]=="failed"]
    parts = []
    if found["high"]:
        parts.append(count(found["high"], "serious problem"))
    if found["medium"] and not run.get("changes"):
        parts.append(count(found["medium"], "medium problem"))
    if failed:
        parts.append(f"{count(len(failed), 'failed check')} (first: {failed[0]['name']})")
    exact = [r for r in run.get("quality",{}).get("reasons",[])
             if r not in GENERAL and not r.startswith((LOW, "Score below", DESCRIBED))]
    detail = exact[:1]
    if parts:
        detail.append("Found " + (", ".join(parts[:-1]) + " and " if len(parts) > 1 else "") + parts[-1])
    if left:
        detail.append(f"{DESCRIBED} {count(len(left), 'file')}: {', '.join(left[:3])}{' and more' if len(left) > 3 else ''}")
    # A plain check never tries to repair, so finding problems is its normal result.
    checking = run["workflow"] in {"review","security","performance","architecture","tests"}
    if (parts or left) and not checking and not run.get("changes") and not exact:
        detail.append("No automatic fix was found" if run.get("ai_notes") else "The free check cannot fix this. Turn AI on to get fixes")
    return {"title":"Problems found" if (parts or left) and not exact and (checking or not run.get("changes")) else "Needs your review",
            "detail":" · ".join(detail) or "Some checks did not pass",
            "fixable":bool(parts or left) and checking}


def verdict(run):
    """One title and a few plain sentences about a finished run. The report starts with them."""
    changes = len(run.get("changes") or [])
    snapshots, checks = run.get("snapshots") or {}, run["checks"]
    if run["status"] not in {"completed", "needs_review"}:
        return {"title": "The run did not finish", "text": [run["events"][-1]["message"] if run.get("events") else "No result was saved."]}

    def sentence(phase):
        found = severities(run, phase)
        failed = sum(c["status"] == "failed" for c in checks[phase])
        words = [count(found[level], f"{name} problem") for level, name in (("high","serious"),("medium","medium"),("low","small")) if found[level]]
        if failed:
            words.append(count(failed, "failed check"))
        return ", ".join(words[:-1]) + (" and " if len(words) > 1 else "") + words[-1] if words else "no problem"
    if attention(run):
        found = explain(run)
        text = [part.rstrip(".") + "." for part in found["detail"].split(" · ")]
        title = found["title"]
    elif changes:
        title, text = f"{count(changes, 'file')} {'was' if changes == 1 else 'were'} fixed", []
    else:
        title, text = "Nothing had to be changed", []
    if unread(run) and not attention(run):
        text.append(UNCHECKED + ".")
        if changes:
            text.append("The changes are proposals. They reach your folder only when you save them.")
    elif snapshots and changes:
        first, last = sentence("before"), sentence("after")
        if first != last:
            text.append(f"Before the changes, the automatic checks found {first}. After the changes, they found {last}.")
        elif first == "no problem":
            text.append("The automatic checks found no problem before or after the changes. The AI agents found what is fixed here.")
        else:
            text.append(f"The automatic checks found {first}, before and after the changes.")
        text.append("The changes are proposals. They reach your folder only when you save them.")
    elif snapshots and title == "Nothing had to be changed":
        text.append(f"The automatic checks found {sentence('after')}.")
    if run.get("notice") and not attention(run):
        text.insert(0, run["notice"])
    if final := described(run, ("judge",)):
        text.append(f"The final AI review has comments about {', '.join(final[:3])}{' and more' if len(final) > 3 else ''}. Read them below.")
    return {"title": title, "text": text}
