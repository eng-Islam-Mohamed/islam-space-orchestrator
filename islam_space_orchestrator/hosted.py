"""One job per run. The server owns the allowed stages, prices and model."""
import json
import re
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

    def ask(self, stage, files, feedback=""):
        limits=self.run.get("limits",{})
        if self.run["model_calls"]>=limits.get("calls",99):
            raise ValueError("Mission request ceiling reached.")
        selected = {}
        for path in dict.fromkeys([*self.run.get("focus",[]),*(x["path"] for x in self.run["findings"]), *files]):
            text = files.get(path, "")
            if (self.run.get("focus") and path not in self.run["focus"]) or not text or not language(path) or len(text.encode()) > 12000 or SENSITIVE.search(text) or SECRET.search(text):
                continue
            if len(selected) < 5 and len(json.dumps({**selected, path:text}, ensure_ascii=False).encode()) < 21000:
                selected[path] = text
        if not selected:
            raise ValueError("No small source file suitable for hosted analysis.")
        self.run["sent"]=list(selected)
        data = json.dumps(dict(approved_outputs=self.run.get("outputs",[]),criteria=self.run.get("criteria",""),goal=self.run["goal"][:1200], source=selected,
                               warnings=[(x["path"],x["title"]) for x in self.run["findings"][:12]],
                               feedback=feedback[:1200], notes={k:v[:400] for k,v in self.run["ai_notes"].items()}),
                          ensure_ascii=False)
        if SECRET.search(data) or SENSITIVE.search(data) or len(data.encode()) > 32000:
            raise ValueError("Hosted input too large or contains a potential secret.")
        self.run["model_calls"] += 1
        try:
            result = access.request("infer", token=self.token, stage=stage, job=self.job, input=data)
        except access.InferenceError as exc:
            self.run["ai_cost"] += exc.cost
            self.run["ai_tokens"] += exc.tokens
            if str(exc) in {"empty_response", "response_truncated", "response_unavailable",
                            "empty_or_unexpected_response"}:
                raise IncompleteResponse(f"{stage}: {exc}. Review saved results. Try a smaller task.") from None
            raise
        if set(result) != {"content", "cost", "tokens"}:
            raise ValueError("Unexpected provider response.")
        self.run["ai_cost"] += result["cost"]
        self.run["ai_tokens"] += result["tokens"]
        content = result["content"]
        if not isinstance(content, str) or not content.strip():
            raise IncompleteResponse(f"{stage}: empty response. Review saved results.")
        content = content.strip()
        if stage=="planner":
            try:return json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$","",content))
            except ValueError:raise ValueError("Planner did not return JSON. Check usage before retrying.") from None
        if stage in {"review","architecture","security","performance","judge"}:
            self.run["ai_notes"][stage] = content[:1600]
            return {}
        try:
            proposed = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", content))["files"]
        except (ValueError, TypeError, KeyError):
            raise IncompleteResponse(f"{stage}: invalid JSON patch. Try a smaller task.") from None
        if not isinstance(proposed, dict):
            raise IncompleteResponse(f"{stage}: invalid patch format.")
        patch = {}
        for raw, text in proposed.items():
            path = safe_name(raw)
            test = path.startswith("tests/") or Path(path).name.startswith("test_") or ".test." in path
            if not isinstance(text,str) or not allowed(path) or not language(path):
                continue
            if self.run.get("planner"):
                if path not in self.run["outputs"] and path not in self.run["focus"]:
                    raise ValueError("Proposal exceeds approved file list.")
                if SECRET.search(text) or SENSITIVE.search(text):
                    raise ValueError("Rejected sensitive output.")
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

