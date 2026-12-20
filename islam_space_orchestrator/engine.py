"""The shared orchestration engine and its evidence ledger."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from threading import Event, Lock
import time

from . import analysis, quality
from .runners import verify
from .access import MODEL
from .hosted import Hosted
from .sources import checked_files, language
from .store import Store, new_id, now

STAGES = [
    ("intake", "Project scan", "Map files and dependencies"),
    ("review", "Code review", "Review source and syntax"),
    ("security", "Security", "Inspect risky source patterns"),
    ("performance", "Performance", "Identify measurement candidates"),
    ("architecture", "Architecture", "Inspect project structure"),
    ("repair", "Repair", "Prepare a proposed change"),
    ("verify", "Verification", "Check baseline and candidate"),
]
WORKFLOWS = {
    "repair": "Diagnose and repair", "review": "Code review", "security": "Security scan",
    "performance": "Performance review", "tests": "Generate tests", "architecture": "Architecture review",
}
EXAMPLE = {
    "README.md": "# Signal Lab\n\nAn example workspace with Python, JavaScript, Java, and C.\n",
    "api/service.py": """from .metrics import average

def summarize(values):
    if not values
        return {"average": 0}
    return {"average": average(values)}
""",
    "api/metrics.py": """def average(values):
    return sum(values) / len(values) if values else 0

def repeated_values(values):
    result = []
    for value in values:
        if result.count(value) == 0:
            result.append(value)
    return result
""",
    "api/__init__.py": "",
    "client/main.js": """import { render } from './render.js';

export function showReading(reading) {
    console.log('reading', reading);
    return render(reading);
}
""",
    "client/render.js": "export const render = reading => String(reading.average);\n",
    "native/metrics.h": "double mean(double total, unsigned int count);\n",
    "native/metrics.c": '#include "metrics.h"\n\ndouble mean(double total, unsigned int count) {\n    return count ? total / count : 0;\n}\n',
    "report/Report.java": """package report;

public class Report {
    public String title() {
        // TODO Include the selected date range.
        return "Signal Lab";
    }
}
""",
    "tests/test_metrics.py": """import unittest
from api.metrics import average
from api.service import summarize

class MetricsTest(unittest.TestCase):
    def test_average(self):
        self.assertEqual(average([2, 4]), 3)

    def test_summary(self):
        self.assertEqual(summarize([]), {"average": 0})
""",
}
# This fixture also demonstrates an evidence-only performance heuristic.
EXAMPLE["api/metrics.py"] = EXAMPLE["api/metrics.py"].replace("result.count(value) == 0", "value not in result")


class Cancelled(Exception):
    """A run stopped at a stage boundary."""


class Engine:
    def __init__(self, root: Path, seed: bool = True):
        self.store = Store(root)
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="islam-run")
        self.cancellations: dict[str, Event] = {}
        self.lock = Lock()
        if seed and not self.store.overview()["projects"]:
            demo = self.store.add_project("Signal Lab", "example", EXAMPLE, "Built-in example", identifier="signal-lab")
            self.start(demo["id"], "repair", "Repair the Python syntax error", False, False, background=False)

    def overview(self) -> dict:
        data = self.store.overview()
        data["workflows"] = WORKFLOWS
        data["stages"] = [{"id": key, "title": title, "description": description}
                          for key, title, description in STAGES]
        return data

    def start(self, project_id: str, workflow: str, goal: str, model: bool,
              tests: bool, *, background: bool = True) -> dict:
        if workflow not in WORKFLOWS:
            raise ValueError("Choose a supported workflow.")
        project = self.store.project(project_id)
        record = {
            "id": new_id(), "project_id": project_id, "project_name": project["name"],
            "base_version": project["version"], "workflow": workflow, "goal": goal,
            "model": MODEL if model else "local", "tests_requested": tests,
            "created": now(), "finished": None, "status": "queued", "attempts": 0, "model_calls": 0,
            "stages": {key: "pending" for key, _, _ in STAGES},
            "events": [], "findings": [], "changes": [], "checks": {"before": [], "after": []},
            "map": {"nodes": [], "edges": []}, "metrics": {},
        }
        cancel = Event()
        with self.lock:
            self.cancellations[record["id"]] = cancel
        self.store.save_run(record)
        if background:
            self.executor.submit(self.execute, deepcopy(record), project["files"], cancel)
            return record
        self.execute(record, project["files"], cancel)
        return self.store.run(record["id"])

    def cancel(self, identifier: str) -> dict:
        record = self.store.run(identifier)
        with self.lock:
            signal = self.cancellations.get(identifier)
            if signal is None:
                raise ValueError("This run is no longer active.")
            signal.set()
        return record

    def execute(self, run: dict, files: dict[str, str], cancel: Event):
        started = time.monotonic()
        current_stage = None
        run["status"] = "running"

        def checkpoint():
            if cancel.is_set():
                raise Cancelled()

        def event(stage: str, status: str, message: str):
            if stage in run["stages"]:
                run["stages"][stage] = status
            run["events"].append({"stage": stage, "status": status, "message": message, "at": now()})
            self.store.save_run(run)

        def begin(stage: str, message: str):
            nonlocal current_stage
            checkpoint()
            current_stage = stage
            event(stage, "running", message)

        workflow = run["workflow"]
        changes = {}
        try:
            begin("intake", "Indexing the workspace snapshot")
            ai = Hosted(run) if run["model"] == MODEL else None
            run["map"] = analysis.project_map(files)
            languages = sorted({item for path in files if (item := language(path)) is not None})
            run["metrics"] = {"files": len(files), "languages": languages,
                              "connections": len(run["map"]["edges"])}
            event("intake", "completed", f"Indexed {len(files)} files across {len(languages)} languages")
            for stage in ("review", "security", "performance", "architecture"):
                if workflow not in {"repair", "review", stage}:
                    run["stages"][stage] = "skipped"
                    continue
                begin(stage, f"{stage.title()} agent started")
                evidence = (analysis.architecture(run["map"]) if stage == "architecture"
                            else analysis.findings(files, stage))
                run["findings"].extend(evidence)
                if ai:
                    ai.ask(stage, files)
                event(stage, "completed", f"{len(evidence)} {stage} findings")
                if ai:
                    event(stage, "completed", run["ai_notes"][stage])
            if workflow in {"repair", "tests"}:
                begin("repair", "Preparing a candidate in the workspace snapshot")
                if workflow == "tests" and run["model"] == "local":
                    changes = analysis.syntax_test(files)
                elif run["model"] == "local":
                    changes = analysis.local_patch(files)
                else:
                    if workflow == "repair":
                        changes = ai.ask("repair", files)
                    checkpoint()
                    event("repair", "running", "Generating regression tests")
                    changes.update(ai.ask("tests", {**files, **changes}))
                changes = {path: value for path, value in changes.items() if files.get(path) != value}
                run["attempts"] = int(bool(changes))
                event("repair", "completed" if changes else "skipped",
                      f"Prepared {len(changes)} proposed file changes" if changes else "No automatic change available")
            else:
                run["stages"]["repair"] = "skipped"
            begin("verify", "Measuring baseline and proposed change")
            original_checks = verify(files, run["tests_requested"])
            run["checks"]["before"] = original_checks
            combined = checked_files({**files, **changes})
            candidate_checks = verify(combined, run["tests_requested"]) if changes else original_checks
            while changes and any(item["status"] == "failed" for item in candidate_checks) and run["attempts"] < 3:
                checkpoint()
                feedback = "\n".join(f"{item['name']}: {item['output']}" for item in candidate_checks
                                     if item["status"] == "failed")
                if run["model"] == "local" and workflow == "repair":
                    correction = analysis.local_patch(combined)
                elif run["model"] != "local":
                    correction = ai.ask(f"retry{run['attempts']}", combined, feedback)
                else:
                    break
                correction = {path: value for path, value in correction.items() if combined.get(path) != value}
                if not correction:
                    break
                changes.update(correction)
                combined = checked_files({**files, **changes})
                run["attempts"] += 1
                event("repair", "completed", f"Prepared repair attempt {run['attempts']}")
                event("verify", "running", f"Checking repair attempt {run['attempts']}")
                candidate_checks = verify(combined, run["tests_requested"])
            checkpoint()
            run["checks"]["after"] = candidate_checks
            run["changes"] = [
                {"path": path, "before": files.get(path), "after": value,
                 "diff": analysis.diff_for(path, files.get(path), value)}
                for path, value in sorted(changes.items()) if files.get(path) != value
            ]
            failed = sum(item["status"] == "failed" for item in candidate_checks)
            blocked = sum(item["status"] == "blocked" for item in candidate_checks)
            passed = sum(item["status"] == "passed" for item in candidate_checks)
            original = quality.inspect_snapshot(files)
            run["snapshots"] = {"before": original, "after": quality.inspect_snapshot(combined) if changes else original}
            run["metrics"].update(passed=passed, failed=failed, blocked=blocked)
            if ai and workflow == "repair":
                checkpoint()
                event("verify", "running", "Reviewing candidate and local checks")
                ai.ask("judge", combined, str(run["metrics"]))
                event("verify", "running", run["ai_notes"]["judge"])
            run["status"] = "needs_review" if failed or blocked else "completed"
            run["quality"] = quality.evaluate(run)
            event("verify", "failed" if failed else "blocked" if blocked else "completed",
                  f"{passed} passed, {failed} failed, {blocked} blocked")
        except Cancelled:
            run["status"] = "cancelled"
            event(current_stage or "run", "cancelled", "Run cancelled at a stage boundary")
        except (ValueError, OSError) as error:
            run["status"] = "failed"
            event(current_stage or "run", "failed", str(error))
        except Exception:
            run["status"] = "failed"
            event(current_stage or "run", "failed", "The engine hit an unexpected error.")
            raise
        finally:
            run["finished"] = now()
            run["metrics"]["elapsed_ms"] = round((time.monotonic() - started) * 1000)
            self.store.save_run(run)
            with self.lock:
                self.cancellations.pop(run["id"], None)

