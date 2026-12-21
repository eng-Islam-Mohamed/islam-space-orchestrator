"""One job per run. The server owns the allowed stages, prices and model."""
import json
import re
from threading import Lock
from .packets import apply_edits, assemble, batches, encode, wire_size
from pathlib import Path
from uuid import uuid4

from . import access
from .sources import checked_files, safe_name, language, allowed, test_file
from .runners import SENSITIVE

SECRET = re.compile(r"iso_(?:usr|adm)_|sk-or-v1-|-----BEGIN .*PRIVATE KEY|sb_secret_")


class IncompleteResponse(ValueError):
    """Stop dependent stages and retain prior evidence for human review."""


class Hosted:
    def __init__(self, run):
        self.job = run.get("planner",{}).get("job") or uuid4().hex
        self.run = run
        self.token = access.credential()
        if not self.token:
            raise ValueError("Run Islam space orchestrator login first.")
        receipt=run.get("planner",{})
        run.update(ai_notes={}, ai_cost=receipt.get("cost",0), ai_tokens=receipt.get("tokens",0))

        self.lock = Lock()
        self.checkpoint = lambda: None
        self.progress = lambda *args: None
        self.sent = set()
        self.denial = None
        run.update(sent=[], coverage={})

    def ask(self, stage, files, feedback="", *, notes=None):
        scope = self.run.get("focus") or files
        paths = dict.fromkeys([*(x["path"] for x in self.run["findings"] if x["path"] in scope), *scope])
        items = [(p, files[p]) for p in paths if files.get(p) and language(p) and allowed(p)
                 and not SECRET.search(files[p]) and not SENSITIVE.search(files[p])]
        if not items:
            raise ValueError("No eligible source in the approved scope.")
        reviews = stage in {"review","security","performance","architecture","judge"}
        context = dict(approved_outputs=self.run.get("outputs",[]), criteria=self.run.get("criteria",""),
                       goal=self.run["goal"][:1200], feedback=feedback[:1200],
                       notes={k:v[:400] for k,v in (self.run["ai_notes"] if notes is None else notes).items()})
        warnings = [(x["path"],x["title"]) for x in self.run["findings"][:12]]
        context["warnings"] = warnings if wire_size(warnings) < 3500 else []
        if SECRET.search(encode(context)) or SENSITIVE.search(encode(context)):
            raise ValueError("Hosted input contains a potential secret.")
        edit = not reviews and stage != "planner"
        total = sum(1 for _ in batches(items, context, edit))
        info = dict(eligible=len(items), batches=total, completed=0, retries=0)
        with self.lock:
            self.run["coverage"][stage] = info
        proposals, ranges, advice, reports = {}, {}, [], []
        for number, selected in enumerate(batches(items, context, edit), 1):
            payload = dict(context, source=selected, batch=number, batches=total)
            data = encode(payload)
            if len(data.encode()) > 32000 or wire_size(payload)>35000:
                raise ValueError("Gateway envelope too large.")
            if SECRET.search(data) or SENSITIVE.search(data):
                raise ValueError("Hosted input contains a potential secret.")
            if total > 1:
                self.progress(stage, number, total)
            for attempt in range(2):
                try:
                    content = self.request(stage, data, selected, number, total, bool(attempt))
                    if not reviews:
                        try:
                            obj = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$","",content))
                            if not isinstance(obj,dict) or (edit and not {"files","edits"}.intersection(obj)):
                                raise ValueError
                        except ValueError:
                            raise IncompleteResponse(f"{stage}: invalid JSON response.") from None
                    break
                except IncompleteResponse:
                    if attempt or not edit:
                        raise
                    info["retries"] += 1
                    data = encode(dict(payload, notes={}, warnings=[], feedback="Return one minimal exact change. Keep JSON short."))
            if reviews:
                reports.append(content)
                with self.lock:
                    self.run["ai_notes"][stage] = "\n\n".join(reports)
            elif stage == "planner":
                advice.append(obj)
            else:
                edits = obj.get("edits", [])
                try:
                    if edits and stage == "tests":
                        raise ValueError("Test generation may only create files.")
                    apply_edits(edits, files, selected, ranges)
                except ValueError as exc:
                    raise IncompleteResponse(str(exc)) from None
                whole = obj.get("files", {})
                if not isinstance(whole,dict):
                    raise IncompleteResponse("Invalid patch format.")
                for path,text in whole.items():
                    if path in selected and selected[path] != files[path]:
                        raise IncompleteResponse("Cannot replace a file from a fragment.")
                    if path in proposals and proposals[path] != text:
                        raise IncompleteResponse("Conflicting proposals from different batches.")
                    if path not in files or path in selected:
                        proposals[path] = text
            info["completed"] += 1
        if reviews:
            return {}
        if stage == "planner":
            result = advice[0].copy()
            for key in ("focus", "outputs", "agents"):
                if any(not isinstance(a.get(key), list) or not all(isinstance(x,str) for x in a[key]) for a in advice):
                    raise ValueError("Invalid planner schema.")
                result[key] = list(dict.fromkeys(x for a in advice for x in a[key]))
            return result
        for path,spans in ranges.items():
            if path in proposals:
                raise IncompleteResponse("Conflicting edit formats.")
            proposals[path] = assemble(files[path], spans)
        return self.validate_patch(stage, files, dict(items), proposals)

    def request(self, stage, data, selected, number, total, again):
        self.checkpoint()
        with self.lock:
            if self.denial:
                raise ValueError(self.denial)
            limit = self.run.get("limits",{}).get("calls")
            if limit is not None and self.run["model_calls"] >= limit:
                raise ValueError("Mission request ceiling reached.")
            self.run["model_calls"] += 1
            for path in selected:
                if path not in self.sent:
                    self.sent.add(path)
                    self.run["sent"].append(path)
        try:
            result = access.request("infer", token=self.token, stage=stage, job=self.job, input=data,
                                    batch=number, batches=total, again=again, compact=True)
        except access.InferenceError as exc:
            with self.lock:
                self.run["ai_cost"] += exc.cost
                self.run["ai_tokens"] += exc.tokens
            if str(exc) in {"empty_response","response_truncated","response_unavailable","empty_or_unexpected_response"}:
                raise IncompleteResponse(f"{stage}: {exc}. Review saved results.") from None
            with self.lock:
                self.denial = str(exc)
            raise
        except ValueError as exc:
            with self.lock:
                self.denial = str(exc)
            raise
        if set(result) != {"content","cost","tokens"}:
            raise ValueError("Unexpected provider response.")
        with self.lock:
            self.run["ai_cost"] += result["cost"]
            self.run["ai_tokens"] += result["tokens"]
        content = result["content"]
        if not isinstance(content,str) or not content.strip():
            raise IncompleteResponse(f"{stage}: empty response.")
        return content.strip()

    def validate_patch(self,stage,files,selected,proposed):
        patch = {}
        for raw, text in proposed.items():
            path = safe_name(raw)
            test = test_file(path) or ".test." in path or path.startswith("tests/") or Path(path).name.startswith("test_")
            if not isinstance(text,str) or not allowed(path) or not language(path):
                continue
            if SECRET.search(text) or SENSITIVE.search(text):
                raise ValueError("Rejected sensitive output.")
            if self.run.get("planner"):
                if path not in self.run["outputs"] and path not in self.run["focus"]:
                    raise ValueError("Proposal exceeds approved file list.")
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

