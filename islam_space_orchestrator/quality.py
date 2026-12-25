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
CLEAN = re.compile(r"\W*(?:no (?:other |further |remaining )?(?:verified|issues|problems|risks)|cannot verify|can't verify|unverified|"
                   r"not verified|dismissed)", re.I)
LAST_LINE = re.compile(r"^\W*REMAINING\W*:\W*(.*)$", re.M)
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


def doubts(run):
    """Places in the changed code where JUDGE still sees a problem, or whole files when it did not name the lines."""
    if not run.get("changes"):
        return []
    note = str(run.get("ai_notes", {}).get("judge", ""))
    lines = LAST_LINE.findall(note)
    if not lines:
        return described(run, ("judge",))
    names = {node["id"].rsplit("/", 1)[-1] for node in run.get("map", {}).get("nodes", [])} | {c["path"].rsplit("/", 1)[-1] for c in run["changes"]}
    places = [mention for line in lines for mention in re.findall(PLACE.pattern + r"(?::\d+(?:[-–]\d+)?)?", line)]
    return list(dict.fromkeys(p for p in places if p.split(":")[0].rsplit("/", 1)[-1] in names))


def clear(run):
    """Whether JUDGE says in its own words, and again in its last line, that no problem is left. Such a note may still name files."""
    note = str(run.get("ai_notes", {}).get("judge", ""))
    lines = [line.strip(" .*`_").casefold() for line in LAST_LINE.findall(note)]
    return bool(lines) and set(lines) == {"none"} and bool(re.search(r"\bno (?:other |further |remaining )?(?:verified )?(?:issues|problems)\b", note, re.I))


OLDER = "This note is older than the last correction:"


def loose(run):
    """Changed files in which the app counts a bracket without a partner, as (path, line, sentence)."""
    from .brackets import unmatched
    return [(c["path"], *found) for c in run.get("changes") or [] if c["after"] and (found := unmatched(c["path"], c["after"]))]


def doubt(run):
    """One sentence about what the final AI review still sees after the changes."""
    if signs := loose(run):
        return "A bracket may be missing in " + ", ".join(f"{path}:{line}" for path, line, _ in signs[:3])
    places = doubts(run)
    if places and str(run["ai_notes"]["judge"]).startswith(OLDER):
        paths = list(dict.fromkeys(place.split(":")[0] for place in places))
        return (f"The AI corrected {', '.join(paths[:3])}{f' and {len(paths) - 3} more' if len(paths) > 3 else ''} "
                "after its final review, and has not read the result again")
    return (f"The final AI review still sees a problem in {', '.join(places[:3])}"
            f"{f' and {len(places) - 3} more' if len(places) > 3 else ''}") if places else ""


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
                "reasons":reasons or ["This run is from an old version and has no grade. Run it again."]}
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
    if run["tests_requested"] and not any(c["status"]=="passed" and c["name"] in SUITES for c in after):
        if any(c["name"] in SUITES for c in after):
            suites = [c for c in after if c["name"] in SUITES]
            stopped = next((c["output"] for c in suites if c["status"] == "blocked" and "Docker is not running" in c["output"]), "")
            reasons.append("The project's own tests did not pass" if any(c["status"] == "failed" for c in suites) else
                           stopped.rstrip(".") or "The project's own tests could not run")
        else:
            reasons.append("This project has no supported test suite. Only syntax checks ran")
    if left := remaining(run):
        reasons.append(f"{DESCRIBED} {count(len(left), 'file')}")
    if left := doubt(run):
        reasons.append(left)
    return {"before":score(first,run["checks"]["before"]), "after":value,
            "minimum":minimum,"passed":not reasons,"reasons":reasons}


UNFINISHED, LOW, SERIOUS = "The run did not finish cleanly", "The grade is below", "A serious problem is still in the code"
def broken(run):
    """Names of the checks that fail after the changes and did not fail before them."""
    before, after = ({c["name"] for c in run["checks"][phase] if c["status"] == "failed"} for phase in ("before", "after"))
    return sorted(after - before)


def savable(run):
    """Whether the changes may be kept or saved. Problems that were there before do not forbid it. The save checks the files again."""
    return run["status"] == "completed" or (run["status"] == "needs_review" and bool(run.get("changes")) and not broken(run))


def unsavable(run):
    """Why the changes of this run may not be kept or saved."""
    failed = broken(run) if run["status"] == "needs_review" else []
    return (f"These changes break a check that passed before: {', '.join(failed[:3])}. Start a new analysis." if failed
            else "Only a finished analysis can be saved.")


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
    """Said when nothing checked the code, for example because the app has no check for its language.
    A new test file of this run that is written correctly says nothing about the code."""
    new = run.get("new_tests", [])
    return "" if any(c["status"] in {"passed", "failed"} and c["name"] not in new for c in run["checks"]["after"]) else UNCHECKED


def untried(run):
    """Said when this run wrote tests that nothing has run yet."""
    waiting = {c["path"] for c in run.get("changes") or []} & set(run.get("new_tests", []))
    if not waiting or any(c["status"] == "passed" and c["name"] in SUITES for c in run["checks"]["after"]):
        return ""
    return f"The new {'test file has' if len(waiting) == 1 else 'test files have'} not run yet"


def partial(run):
    """Said when a project is so large that the agents did not read all of it."""
    read = [stats for stage, stats in (run.get("coverage") or {}).items() if stage in REVIEWERS and stats.get("skipped")]
    if not read:
        return ""
    least, parts = min(read, key=lambda stats: stats["reviewed"]), sorted({path for stats in read for path in stats.get("partly", [])})
    return (f"This project is large. The AI agents read {least['reviewed']} of {count(least['eligible'], 'file')}"
            + (f" and a part of {', '.join(parts[:2])}{' and others' if len(parts) > 2 else ''}" if parts else ""))


SUITES = {"Python tests", "JavaScript tests", "Java Maven tests", "C make test"}


def unfixed(run):
    """The serious problems that the changes of this run leave in the code."""
    number = severities(run)["high"] if run.get("changes") else 0
    return f"{count(number, 'serious problem')} {'is' if number == 1 else 'are'} still in the code" if number else ""


def added(before, after):
    """Serious findings that the changes introduce, and those that were already there. Lines move, so titles identify them."""
    was, now = (Counter((f["path"], f["title"]) for f in shot["findings"] if f["severity"] == "high") for shot in (before, after))
    return (now - was).total(), (now & was).total()


def outcomes(run):
    """For each finding of a run that changed something: is it fixed, or still in the code?"""
    if not run.get("changes") or not run.get("snapshots"):
        return []
    left, result = Counter((f["path"], f["title"]) for f in run["snapshots"]["after"]["findings"]), []
    for item in run["findings"]:
        key = item["path"], item["title"]
        result.append("still there" if left[key] > 0 else "fixed")
        left[key] -= 1
    return result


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
    for left in (partial(run), untried(run)):
        if left:
            text.append(left + ".")
    if left := doubt(run):
        text.append(left + ". Read its note below.")
    elif not clear(run) and (final := described(run, ("judge",))):
        text.append(f"The final AI review has comments about {', '.join(final[:3])}{' and more' if len(final) > 3 else ''}. Read them below.")
    return {"title": title, "text": text}
