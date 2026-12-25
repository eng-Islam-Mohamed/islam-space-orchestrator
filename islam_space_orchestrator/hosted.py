"""One job per run. The server owns the allowed stages, prices and model."""
from collections import Counter
import json
import os
import re
from threading import Lock
from .packets import apply_edits, assemble, batches, encode, wire_size
from pathlib import Path
from uuid import uuid4

from . import access
from .account import reason
from .brackets import unmatched
from .messages import MESSAGES, MISUNDERSTOOD, SIGN_IN_AGAIN, STATES, UNUSABLE, explain
from .sources import LANGUAGES, checked_files, safe_name, language, allowed, test_file
from .quality import REVIEWERS
from .runners import SENSITIVE

SECRET = re.compile(r"iso_(?:usr|adm)_|sk-or-v1-|-----BEGIN .*PRIVATE KEY|sb_secret_")


# The sentences of an account that has lost its access.
ENDED = {MESSAGES[code] for code, state in STATES.items() if state in SIGN_IN_AGAIN}
UNFIT = "the AI suggested changes that do not fit your code. They were left out."


class IncompleteResponse(ValueError):
    """Stop dependent stages and retain prior evidence for human review."""


class InterruptedStage(IncompleteResponse):
    """The gateway did not confirm completion. Never replay the paid request."""


CRITICAL = {"planner", "implement", "repair", "retry1", "retry2", "security"}


def effort(stage, size):
    """Reasoning depth per agent. Critical agents think at max on batches small enough to leave room for the reply.
    The gateway lowers the level by one on the automatic retry, so a truncated reply still completes."""
    if stage in CRITICAL:
        return "max" if size < 12000 else "high"
    return "high" if stage == "review" else "medium"


def review_limit():
    """Batches per review agent. Large projects review their most informative files first. 0 means no limit."""
    try:
        return max(0, int(os.environ.get("ISLAM_REVIEW_BATCHES", "12")))
    except ValueError:
        return 12


ENDINGS = "|".join(sorted((ending[1:] for ending in LANGUAGES), key=len, reverse=True))
MENTION = re.compile(rf"[\w./\[\]-]+\.(?:{ENDINGS})\b", re.I)


CITE = re.compile(r"(" + MENTION.pattern + r")(?::(\d+)(?:[-–](\d+))?)?", re.I)


# FIXER repairs a few faulty files completely, and forgets some when it gets many at once.
FILES_AT_ONCE = 6
# How much of each reviewer's list an agent gets. A shorter share hides problems from FIXER.
NOTE_SPACE = 2400
NUMBERED = ("Each source line starts with its line number and a tab. They are not part of the code. "
            "Use this number when you name a line. ")
EXAMPLE = ("For each function, work out one small example by hand and compare the result with its name and its comment. "
           "Read each file to its last line and report code that cannot run: a missing bracket, quote or separator, "
           "or a missing closing word such as \"end\". ")
TASKS = {
    "review": NUMBERED + EXAMPLE + "Follow the values through each function: units and percentages, text used as numbers, "
              "boundaries, empty input, odd and negative numbers, loops that never end. "
              "Name every faulty file. When there are many, use a few words for each problem.",
    "judge": NUMBERED + EXAMPLE + "The source is the code after the changes. Report each problem that is still in it. "
             "End with one last line: \"REMAINING: none\", or \"REMAINING:\" and file:line of each of these problems.",
    "repair": "Fix every problem of the notes and the warnings that you can confirm in the source, not only the first. "
              "The notes can miss a file: read each file, and also repair code that cannot run or that contradicts its own comment. "
              "Send one small exact edit for each problem. An \"old\" text must occur only once in the file as you received it, "
              "and two edits never touch the same text. "
              "\"cited\" shows the code of the lines that the notes name.",
    "tests": "Test the behaviour that the changes repaired. The tests must pass with the supplied source: check every assertion "
             "against it, also that a text you forbid is not a part of a correct longer text. Write them in the language of the source, "
             "with the test tool that the project already uses or that the language includes (Python: unittest, JavaScript: node:test). "
             "No other packages. When the source gives a wrong result, leave this case out: never expect a wrong result. "
             "For HTML, CSS and other languages without such a tool, answer with no files.",
}


def task_of(stage):
    """What this version of the app asks from an agent, in addition to its role at the AI service."""
    return TASKS.get("review" if stage in REVIEWERS else "repair" if stage.startswith("retry") else stage)


def numbered(text):
    """The source as reviewers read it. Agents that count the lines themselves name wrong lines."""
    return "".join(f"{number}\t{line}" for number, line in enumerate(text.splitlines(keepends=True), 1))


def turned(group, turn):
    """The same files, but the first quarter, half or three quarters of them moved to the end."""
    paths = list(group)
    start = turn * len(paths) // len(REVIEWERS)
    return {path: group[path] for path in paths[start:] + paths[:start]}


def misplaced(stage, obj, files, selected, ranges):
    """The changes of one answer that cannot be placed in the source, each tried in the given order."""
    edits = obj.get("edits", [])
    if stage == "tests" or not isinstance(edits, list):
        return []
    trial, wrong = {path: list(spans) for path, spans in ranges.items()}, []
    for change in edits:
        try:
            apply_edits([change], files, selected, trial)
        except ValueError:
            wrong.append(change)
    return wrong


def shorten(text, space):
    """Whole lines that fit, so that no problem arrives cut in half."""
    if len(text) <= space:
        return text
    cut = text[:space]
    end = cut.rfind("\n")
    return cut[:end] if end >= space // 2 else cut


def relevant(notes, selected, space=NOTE_SPACE):
    """Keep note paragraphs about this batch's files, or about no file at all."""
    names = {p for p in selected} | {Path(p).name for p in selected}
    kept = {}
    for stage, text in notes.items():
        parts = [part for part in str(text).split("\n\n")
                 if not (found := MENTION.findall(part)) or any(m in names or Path(m).name in names for m in found)]
        if parts:
            kept[stage] = shorten("\n\n".join(parts), space)
    return kept


class Hosted:
    def __init__(self, run):
        self.job = run.get("planner",{}).get("job") or uuid4().hex
        self.run = run
        self.token = access.credential()
        if not self.token:
            raise ValueError("Sign in first. Run: islam login")
        receipt=run.get("planner",{})
        run.update(ai_notes={}, ai_cost=receipt.get("cost",0), ai_tokens=receipt.get("tokens",0))

        self.lock = Lock()
        self.checkpoint = lambda: None
        self.progress = lambda *args: None
        self.sent = set()
        self.changed = []
        self.denial = None
        self.asked_twice = set()
        run.update(sent=[], coverage={})

    def targets(self, files):
        """Files the reviews named, plus files with high-severity local findings."""
        names = {}
        for path in files:
            names.setdefault(Path(path).name, []).append(path)
        found = [x["path"] for x in self.run["findings"] if x["severity"] == "high" and x["path"] in files]
        found += [path for path, text in files.items() if unmatched(path, text)]
        clean = re.compile(r"\W*(?:no (?:other )?verified|cannot verify|can't verify|unverified|no issues)", re.I)
        for text in self.run["ai_notes"].values():
            reported = "\n\n".join(p for p in str(text).split("\n\n") if not clean.match(p))
            for mention in MENTION.findall(reported):
                mention = mention.lstrip("./")
                if mention in files:
                    found.append(mention)
                elif len(names.get(Path(mention).name, [])) == 1:
                    found.append(names[Path(mention).name][0])
        return list(dict.fromkeys(found))

    def companions(self, files, items):
        """Small files that no note names, as many as fit beside the others in the last part. A reviewer can forget a file."""
        named, room = {path for path, _ in items}, -len(items) % FILES_AT_ONCE
        if len(files) > 60 or sum(len(text) for _, text in items[len(items) - (FILES_AT_ONCE - room):]) > 5000:
            return []
        others = sorted(((len(text), path) for path, text in files.items() if path not in named and text and len(text) <= 1500
                         and language(path) and not test_file(path) and allowed(path)
                         and not SECRET.search(text) and not SENSITIVE.search(text)))
        return [(path, files[path]) for _, path in others[:room]]

    def prioritize(self, items):
        """Most informative files first: local findings, then widely imported files, then entry points."""
        rank = {"high": 0, "medium": 1, "low": 2}
        flagged = {}
        for x in self.run["findings"]:
            flagged[x["path"]] = min(flagged.get(x["path"], 3), rank.get(x["severity"], 2))
        imported = {}
        for edge in self.run.get("map", {}).get("edges", []):
            imported[edge["target"]] = imported.get(edge["target"], 0) + 1
        entry = re.compile(r"(?:^|/)(?:main|index|app|page|layout|route|server|api|auth|middleware)\.\w+$", re.I)

        def key(item):
            path, text = item
            return (flagged.get(path, 3), -imported.get(path, 0), not entry.search(path), test_file(path), len(text))
        return sorted(items, key=key)

    def citations(self, files, notes=None):
        """Line ranges the reviews cited per file. None means the file was named without a line."""
        names = {}
        for path in files:
            names.setdefault(Path(path).name, []).append(path)
        cited = {}
        for text in self.run["ai_notes"].values() if notes is None else notes:
            for raw, start, end in CITE.findall(str(text)):
                raw = raw.lstrip("./")
                path = raw if raw in files else (names[Path(raw).name][0] if len(names.get(Path(raw).name, [])) == 1 else None)
                if path:
                    cited.setdefault(path, []).append((int(start), int(end or start)) if start else None)
        return cited

    def cited_code(self, files, notes):
        """The code of the lines that the notes name. FIXER gets the source without line numbers."""
        found = {}
        for path, spans in self.citations(files, notes).items():
            lines = files[path].splitlines()
            for first, last in sorted({span for span in spans if span}):
                if code := "\n".join(lines[first-1:min(last, first+4)]).strip()[:200]:
                    found[f"{path}:{first}"] = code
        return dict(list(found.items())[:60])

    @staticmethod
    def excerpt(text, spans, margin=60):
        """The cited regions with surrounding context. Whole file when any mention has no line."""
        if not spans or None in spans:
            return text
        lines = text.splitlines(keepends=True)
        windows = sorted((max(0, a - margin - 1), min(len(lines), b + margin)) for a, b in spans)
        merged = [list(windows[0])]
        for a, b in windows[1:]:
            if a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        if merged == [[0, len(lines)]]:
            return text
        return "\n…\n".join("".join(lines[a:b]) for a, b in merged)

    def ask(self, stage, files, feedback="", *, notes=None, again=False):
        """Send one stage. "again" asks an agent that already answered in this run a second time."""
        scope = self.run.get("focus") or files
        if (stage == "tests" or stage.startswith("retry")) and self.changed and not self.run.get("focus"):
            # Tests and corrections cover the files the repair changed, plus files a failing check names.
            failing = [m.lstrip("./") for m in MENTION.findall(feedback) if m.lstrip("./") in files]
            scope = list(dict.fromkeys([*self.changed, *failing]))
            scope = [p for p in scope if p in files] or files
        elif (stage in {"repair", "tests"} or stage.startswith("retry")) and not self.run.get("focus"):
            # Repair only what the reviews and failing checks name. Sending every file wastes calls and time.
            failing = [m.lstrip("./") for m in MENTION.findall(feedback) if m.lstrip("./") in files]
            scope = list(dict.fromkeys([*failing, *self.targets(files)])) or files
        elif stage == "judge" and not self.run.get("focus"):
            # The judge reviews the proposed changes and what the reviews named, not the whole project again.
            changed = [c["path"] for c in self.run.get("changes", []) if c["path"] in files]
            scope = list(dict.fromkeys([*changed, *self.targets(files)])) or files
        def eligible(scope):
            paths = dict.fromkeys([*(x["path"] for x in self.run["findings"] if x["path"] in scope), *scope])
            return [(p, files[p]) for p in paths if files.get(p) and language(p) and allowed(p)
                    and not SECRET.search(files[p]) and not SENSITIVE.search(files[p])]
        items = named = eligible(scope) if scope is not files else []
        if not items and not self.run.get("focus"):
            items = eligible(files)
        if stage == "repair" and not self.run.get("focus"):
            # Send the cited regions, not whole files. Edits still match against the full original.
            cited = self.citations(files)
            items = [(p, self.excerpt(t, cited.get(p))) for p, t in items]
        # Line numbers are true only for the version of the code that the author of the note has read.
        cited_code = self.cited_code(files, self.run["ai_notes"].values() if stage == "repair" else [feedback]
                                     ) if stage == "repair" or stage.startswith("retry") else {}
        if not items:
            raise ValueError("There is no code file here that can be sent to the AI.")
        # Without a named file nothing is known to be wrong, and one look at the project is enough.
        several = (stage == "repair" or stage.startswith("retry")) and bool(named) and not self.run.get("focus")
        if several or stage == "judge" and not self.run.get("focus"):
            items += self.companions(files, items)
        reviews = stage in {"review","security","performance","architecture","judge"}
        prior = self.run["ai_notes"] if notes is None else notes
        context = dict(approved_outputs=self.run.get("outputs",[]), criteria=self.run.get("criteria",""),
                       goal=self.run["goal"][:1200], feedback=feedback[:NOTE_SPACE], notes={})
        if task := task_of(stage):
            context["task"] = task
        if self.run.get("rules"):
            context["project_rules"] = dict(
                instruction="The developer set these rules for this project. Every change must follow them. "
                            "In a review, report code that breaks one of them.", rules=self.run["rules"])
        if self.run.get("protected"):
            context["protected_paths"] = dict(instruction="Never change or create anything in these paths.",
                                              paths=self.run["protected"])
        warnings = [(x["path"],x["title"]) for x in self.run["findings"][:12]]
        context["warnings"] = warnings if wire_size(warnings) < 3500 else []
        # Long lists and long rules share one request with the source. The lists give way, never the source.
        space = NOTE_SPACE
        while True:
            context["notes"] = {k: shorten(str(v), space) for k, v in prior.items()}
            if space <= 300 or wire_size(context) <= 20000:
                break
            space //= 2
        if SECRET.search(encode(context)) or SENSITIVE.search(encode(context)):
            raise ValueError("Nothing was sent to the AI, because the text looks like it holds a password or a key.")
        edit = not reviews and stage != "planner"
        tolerant = reviews or stage in {"repair", "tests"} or stage.startswith("retry")
        if reviews and stage != "judge" and not self.run.get("focus"):
            items = self.prioritize(items)
        if reviews:
            items = [(path, numbered(text)) for path, text in items]
        groups = list(batches(items, context, edit, FILES_AT_ONCE if several else None))
        if stage in REVIEWERS:
            # Each reviewer starts with other files. The files at the end of one list get the least attention.
            groups = [turned(group, REVIEWERS.index(stage)) for group in groups]
        limit = review_limit()
        if reviews and limit and len(groups) > limit:
            groups = groups[:limit]
        sent = Counter()
        for group in groups:
            sent.update({path: len(part) for path, part in group.items()})
        whole = sum(sent[path] == len(text) for path, text in items)
        total = len(groups)
        # A file that is too large for the limit is read from its start, and counts as skipped.
        info = dict(eligible=len(items), batches=total, completed=0, retries=0, gaps=[],
                    reviewed=whole, skipped=len(items) - whole, partly=[path for path, text in items if 0 < sent[path] < len(text)])
        with self.lock:
            self.run["coverage"][stage] = info
        proposals, ranges, advice, reports = {}, {}, [], []
        for number, selected in enumerate(groups, 1):
            # Only send warnings and notes about files in this batch. Others make the model discuss absent files.
            share = space
            while True:
                local = dict(context, warnings=[w for w in context["warnings"] if w[0] in selected],
                             notes=relevant(prior, selected, share))
                if code := {place: text for place, text in cited_code.items() if place.rsplit(":", 1)[0] in selected}:
                    local["cited"] = code
                if signs := {path: f"line {found[0]}: {found[1]}" for path in selected if (found := unmatched(path, files[path]))}:
                    local["brackets"] = dict(instruction="An automatic count of the brackets. Confirm it in the source: it can be wrong.", files=signs)
                payload = dict(local, source=selected, batch=number, batches=total)
                data = encode(payload)
                if len(data.encode()) <= 32000 and wire_size(payload) <= 35000:
                    break
                if cited_code:
                    cited_code = {}
                elif share > 100:
                    share //= 2
                else:
                    raise ValueError("This part of the project is too large to send to the AI.")
            if SECRET.search(data) or SENSITIVE.search(data):
                raise ValueError("Nothing was sent to the AI, because the text looks like it holds a password or a key.")
            if total > 1:
                self.progress(stage, number, total)
            try:
                for attempt in range(1, 2) if again else range(2):
                    try:
                        content = self.request(stage, data, selected, number, total, bool(attempt))
                        if not reviews:
                            try:
                                obj = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$","",content))
                                if not isinstance(obj,dict) or (edit and not {"files","edits"}.intersection(obj)):
                                    raise ValueError
                            except ValueError:
                                raise IncompleteResponse(f"{stage}: the AI gave an answer that cannot be used.") from None
                            if edit and not attempt and (wrong := misplaced(stage, obj, files, selected, ranges)):
                                # Nothing is lost yet: say which changes do not fit and get a complete answer.
                                info["retries"] += 1
                                data = encode(dict(payload, feedback="Your last answer was not used. These \"old\" texts do not occur "
                                                   "exactly once in the source: " + encode(wrong)[:900] + " Send all the changes again. "
                                                   "Copy each \"old\" text exactly, with enough text around it to occur only once."))
                                if len(data.encode()) <= 32000:
                                    continue
                        break
                    except InterruptedStage:
                        raise
                    except IncompleteResponse:
                        # Every batch gets one more try with a shorter request before it is skipped.
                        if attempt:
                            raise
                        info["retries"] += 1
                        data = encode(dict(payload, notes={}, warnings=[],
                                           feedback="Return one minimal exact change. Keep JSON short." if edit
                                           else "Reply briefly: list only verified issues in the supplied files."))
            except IncompleteResponse as error:
                # Review batches are advisory and repair batches are independent fragments:
                # record the gap and keep working on the remaining files.
                if not tolerant or isinstance(error, InterruptedStage):
                    raise
                info["gaps"].append(f"{error} Files: {', '.join(selected)[:160]}")
                continue
            if attempt:
                self.asked_twice.add(stage)
            if reviews:
                reports.append(content)
                with self.lock:
                    self.run["ai_notes"][stage] = "\n\n".join(reports)
            elif stage == "planner":
                advice.append(obj)
            else:
                saved = ({k: list(v) for k, v in ranges.items()}, dict(proposals))
                try:
                    if wrong := misplaced(stage, obj, files, selected, ranges):
                        kept = [e for e in obj["edits"] if e not in wrong]
                        if not kept and not obj.get("files"):
                            raise IncompleteResponse(f"{stage}: {UNFIT}")
                        obj = dict(obj, edits=kept)
                        info["gaps"].append(f"{len(wrong)} suggested change{'s do' if len(wrong) > 1 else ' does'} not fit your code and "
                                            f"{'were' if len(wrong) > 1 else 'was'} left out. Files: {', '.join(selected)[:160]}")
                    self.collect(stage, obj, files, selected, ranges, proposals)
                except IncompleteResponse as error:
                    if not tolerant:
                        raise
                    # Drop only this batch's edits. Edits from other batches stay.
                    ranges.clear(); ranges.update(saved[0]); proposals.clear(); proposals.update(saved[1])
                    info["gaps"].append(f"{error} Files: {', '.join(selected)[:160]}")
                    continue
            info["completed"] += 1
        if tolerant and not info["completed"]:
            raise IncompleteResponse(info["gaps"][0] if info["gaps"] else f"{stage}: the AI did not finish.")
        if reviews:
            return {}
        if stage == "planner":
            result = advice[0].copy()
            for key in ("focus", "outputs", "agents"):
                if any(not isinstance(a.get(key), list) or not all(isinstance(x,str) for x in a[key]) for a in advice):
                    raise ValueError("The AI could not make a plan. Try again, or describe it in other words.")
                result[key] = list(dict.fromkeys(x for a in advice for x in a[key]))
            return result
        for path,spans in ranges.items():
            if path in proposals:
                raise IncompleteResponse(f"{stage}: {UNFIT}")
            proposals[path] = assemble(files[path], spans)
        return self.validate_patch(stage, files, dict(items), proposals)

    @staticmethod
    def collect(stage, obj, files, selected, ranges, proposals):
        """Validate one batch's edits and new files, adding them to the shared proposal."""
        # Test generation may only create files. Edits to existing files are dropped, not fatal.
        edits = [] if stage == "tests" else obj.get("edits", [])
        try:
            apply_edits(edits, files, selected, ranges)
        except ValueError:
            raise IncompleteResponse(f"{stage}: {UNFIT}") from None
        whole = obj.get("files", {})
        if not isinstance(whole, dict):
            raise IncompleteResponse(f"{stage}: {UNFIT}")
        for path, text in whole.items():
            if stage == "tests" and path in files:
                continue  # Test generation may only create files. Ignore rewrites of existing ones.
            if path in selected and selected[path] != files[path]:
                raise IncompleteResponse(f"{stage}: {UNFIT}")
            if path in proposals and proposals[path] != text:
                raise IncompleteResponse(f"{stage}: {UNFIT}")
            if path not in files or path in selected:
                proposals[path] = text

    def can_ask_again(self, stage):
        """The AI service accepts each agent twice in one run, and the second time only for the same single part."""
        return self.run["coverage"].get(stage, {}).get("batches") == 1 and stage not in self.asked_twice and not self.denial

    def request(self, stage, data, selected, number, total, again):
        self.checkpoint()
        with self.lock:
            if self.denial:
                raise ValueError(self.denial)
            limit = self.run.get("limits",{}).get("calls")
            if limit is not None and self.run["model_calls"] >= limit:
                raise ValueError("The AI request limit of this plan is reached.")
            self.run["model_calls"] += 1
            for path in selected:
                if path not in self.sent:
                    self.sent.add(path)
                    self.run["sent"].append(path)
        try:
            result = access.request("infer", token=self.token, stage=stage, job=self.job, input=data,
                                    batch=number, batches=total, again=again, compact=True,
                                    effort=effort(stage, len(data.encode())))
            result = access.wait_for_result(result, self.token, self.checkpoint)
        except access.InferenceError as exc:
            with self.lock:
                self.run["ai_cost"] += exc.cost
                self.run["ai_tokens"] += exc.tokens
            if str(exc) == "upstream_unavailable" or str(exc).startswith("upstream_http_"):
                # The gateway released the hold at zero cost. Skip this batch; later batches can continue.
                raise IncompleteResponse(f"{stage}: the AI service is not available for the moment. Try again in a few minutes.") from None
            if str(exc) in {"worker_limit","worker_interrupted","unknown_ticket"}:
                with self.lock:
                    self.run["usage_unconfirmed"] = True
                if str(exc) == "unknown_ticket" and (why := reason(exc)) in ENDED:
                    # The account lost its access while the AI was working, so its answer is not given out.
                    with self.lock:
                        self.denial = why
                    raise ValueError(why) from None
                raise InterruptedStage(
                    f"{stage}: the AI service stopped before it answered. The cost of this request is not known, "
                    "so it was not sent again."
                ) from None
            if str(exc) == "busy" and self.run.get("usage_unconfirmed"):
                raise InterruptedStage(f"{stage}: an earlier request is still open at the AI service. Try again in a few minutes.") from None
            if str(exc) in UNUSABLE:
                raise IncompleteResponse(f"{stage}: the AI answer was empty or cut short.") from None
            if str(exc) in MISUNDERSTOOD:  # Only this part is lost. The other parts can still be sent.
                raise IncompleteResponse(f"{stage}: {explain(exc)}") from None
            why = reason(exc)
            with self.lock:
                self.denial = why
            raise ValueError(self.denial) from None
        except ValueError as exc:
            why = reason(exc)
            with self.lock:
                self.denial = why
            raise ValueError(self.denial) from None
        if set(result) != {"content","cost","tokens"}:
            raise ValueError("The AI service gave an unexpected answer. Try again.")
        with self.lock:
            self.run["ai_cost"] += result["cost"]
            self.run["ai_tokens"] += result["tokens"]
        content = result["content"]
        if not isinstance(content,str) or not content.strip():
            raise IncompleteResponse(f"{stage}: the AI answer was empty or cut short.")
        return content.strip()

    def validate_patch(self,stage,files,selected,proposed):
        patch = {}
        for raw, text in proposed.items():
            path = safe_name(raw)
            test = test_file(path) or ".test." in path or path.startswith("tests/") or Path(path).name.startswith("test_")
            if not isinstance(text,str) or not allowed(path) or not language(path):
                continue
            if SECRET.search(text) or SENSITIVE.search(text):
                raise ValueError("The AI answer looks like it holds a password or a key, so it was not used.")
            if self.run.get("planner"):
                if path not in self.run["outputs"] and path not in self.run["focus"]:
                    raise ValueError("The AI wanted to change files that you did not approve. Nothing was used.")
                if stage=="tests":
                    if path not in files and test_file(path):patch[path]=text
                elif not test and (path in selected or path not in files) and files.get(path)!=text:
                    patch[path]=text
                continue
            if stage == "tests":
                if path not in files and test_file(path):
                    patch[path] = text
            elif path in selected and not test and files[path] != text:
                patch[path] = text
        checked_files({**files, **patch})
        return patch

