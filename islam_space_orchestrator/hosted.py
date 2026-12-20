"""One job per run. The server owns the allowed stages, prices and model."""
import json
import re
from pathlib import Path
from uuid import uuid4

from . import access
from .sources import checked_files, safe_name, language, allowed
from .runners import SENSITIVE

SECRET = re.compile(r"iso_(?:usr|adm)_|sk-or-v1-|-----BEGIN .*PRIVATE KEY|sb_secret_")


class Hosted:
    def __init__(self, run):
        self.job = uuid4().hex
        self.run = run
        self.token = access.credential()
        if not self.token:
            raise ValueError("Run Islam space orchestrator login first.")
        run.update(ai_notes={}, ai_cost=0, ai_tokens=0)

    def ask(self, stage, files, feedback=""):
        selected = {}
        for path in dict.fromkeys([*(x["path"] for x in self.run["findings"]), *files]):
            text = files.get(path, "")
            if not text or not language(path) or len(text.encode()) > 12000 or SENSITIVE.search(text) or SECRET.search(text):
                continue
            if len(selected) < 5 and len(json.dumps({**selected, path:text}, ensure_ascii=False).encode()) < 21000:
                selected[path] = text
        if not selected:
            raise ValueError("No small source file suitable for hosted analysis.")
        data = json.dumps(dict(goal=self.run["goal"][:1200], source=selected,
                               warnings=[(x["path"],x["title"]) for x in self.run["findings"][:12]],
                               feedback=feedback[:1200], notes={k:v[:400] for k,v in self.run["ai_notes"].items()}),
                          ensure_ascii=False)
        if SECRET.search(data) or SENSITIVE.search(data) or len(data.encode()) > 32000:
            raise ValueError("Hosted input too large or contains a potential secret.")
        self.run["model_calls"] += 1
        result = access.request("infer", token=self.token, stage=stage, job=self.job, input=data)
        if set(result) != {"content", "cost", "tokens"}:
            raise ValueError("Unexpected provider response.")
        self.run["ai_cost"] += result["cost"]
        self.run["ai_tokens"] += result["tokens"]
        content = result["content"].strip()
        if stage in {"review","architecture","security","performance","judge"}:
            self.run["ai_notes"][stage] = content[:1600]
            return {}
        try:
            proposed = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", content))["files"]
        except (ValueError, TypeError, KeyError):
            raise ValueError("Model did not return a JSON patch.") from None
        if not isinstance(proposed, dict):
            raise ValueError("Invalid patch format.")
        patch = {}
        for raw, text in proposed.items():
            path = safe_name(raw)
            test = path.startswith("tests/") or Path(path).name.startswith("test_") or ".test." in path
            if not isinstance(text,str) or not allowed(path) or not language(path):
                continue
            if stage == "tests":
                if path not in files and path.startswith("tests/"):
                    patch[path] = text
            elif path in selected and not test and files[path] != text:
                patch[path] = text
        checked_files({**files, **patch})
        return patch

