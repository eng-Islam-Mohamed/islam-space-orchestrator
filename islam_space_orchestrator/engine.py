"""The shared orchestration engine and its evidence ledger."""

from concurrent.futures import ThreadPoolExecutor, wait
from copy import deepcopy
from pathlib import Path
from threading import Event, Lock
import time

from . import analysis, quality, plans
from .runners import verify
from .access import MODEL
from .hosted import Hosted, IncompleteResponse, InterruptedStage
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
    "repair": "Find and fix problems", "review": "Review the code", "security": "Check security",
    "performance": "Check performance", "tests": "Write tests", "architecture": "Check structure",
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
        from .store import state_directory
        self.profile_root = state_directory()
        self.local_root = self.profile_root if root.resolve()==self.profile_root.resolve() else None
        self.switching = False
        self.store = Store(root)
        self.executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="islam-run")
        self.cancellations: dict[str, Event] = {}
        self.lock = Lock()
        if seed:
            self.seed()

    def seed(self):
        """A finished sample for an empty workspace."""
        if not self.store.overview()["projects"]:
            demo = self.store.add_project("Signal Lab", "example", EXAMPLE, "Built-in example", identifier="signal-lab")
            self.start(demo["id"], "repair", "Repair the Python syntax error", False, False, background=False)

    def recent_project(self) -> str | None:
        """The user's last project. The sample never counts as a choice."""
        data = self.store.overview()
        own = {item["id"] for item in data["projects"] if item["source"] != "example"}
        used = [run["project_id"] for run in data["runs"]] + [item["id"] for item in data["projects"]]
        return next((item for item in used if item in own), None)

    def busy(self) -> bool:
        with self.lock:
            return bool(self.cancellations)

    def switch(self, root: Path):
        """Point this running session at another account's workspace. Everything shares this store."""
        from .workspace import Workspace
        self.store.open(root)
        Workspace(self.store)  # Creates the disk journal in the new workspace.
        self.profile_root = self.local_root = root
        self.seed()

    def overview(self) -> dict:
        data = self.store.overview()
        data["workflows"] = WORKFLOWS
        data["stages"] = [{"id": key, "title": title, "description": description}
                          for key, title, description in STAGES]
        return data

    def start(self, project_id: str, workflow: str, goal: str, model: bool,
              tests: bool, *, background: bool = True, plan=None, version=None,run_id=None,recipe="analysis",pause=False,focus=None,limits=None,mission=None) -> dict:
        if workflow not in WORKFLOWS:
            raise ValueError("Choose a supported workflow.")
        from .store import state_directory
        if self.local_root and self.local_root!=state_directory():
            raise ValueError("Account changed. Restart this session.")
        project = self.store.project(project_id)
        if version is not None and version!=project["version"]:
            raise ValueError("Project revision changed.")
        plan=plans.compile_plan(workflow,raw=plan,hosted=model)
        from .decisions import active,guidance,remember
        policies=active(remember(self.store,project_id))
        record = {
            **guidance(policies),
            "focus":focus or [],"limits":limits or {},"active_seconds":0,
            "local_decisions":[p["id"] for p in policies],
            "plan":plan, "pipeline_name":plan["name"],
            "id": run_id or new_id(), "recipe":recipe, "pause":pause, "project_id": project_id, "project_name": project["name"],
            "base_version": project["version"], "workflow": workflow, "goal": goal,
            "model": MODEL if model else "local", "tests_requested": tests,
            "created": now(), "finished": None, "status": "queued", "attempts": 0, "model_calls": 0,
            "stages": {key: "pending" for key, _, _ in STAGES},
            "nodes":{n["stage"]:"pending" for n in plan["nodes"]},
            "events": [], "findings": [], "changes": [], "checks": {"before": [], "after": []},
            "map": {"nodes": [], "edges": []}, "metrics": {},
        }
        if mission:
            record.update(planner=mission["planner"],outputs=mission["outputs"],criteria=mission["criteria"],model_calls=mission.get("calls_used",1))
        cancel = Event()
        with self.lock:
            self.cancellations[record["id"]] = cancel
        self.store.save_run(record)
        if background:
            self.executor.submit(self.execute, deepcopy(record), project["files"], cancel)
            return record
        self.execute(record, project["files"], cancel)
        return self.store.run(record["id"])

    def resume_candidate(self,identifier):
        """Claim a confirmed proposal once. No new AI call is allowed on this path."""
        from .store import Conflict
        with self.store.connection(True) as db:
            run=self.store.read(db,'runs',identifier)
            project=self.store.read(db,'projects',run['project_id'])
            if run['status']!='paused' or project['version']!=run['base_version']:
                raise Conflict('Cannot resume a stale or active proposal.')
            run.update(status='queued',finished=None,pause=False)
            self.store.write(db,'runs',run)
        cancel=Event()
        with self.lock:
            self.cancellations[identifier]=cancel
        self.execute(run,project['files'],cancel)
        return self.store.run(identifier)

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
            duration = run.get("limits", {}).get("seconds")
            if duration is not None and run.get("active_seconds",0)+time.monotonic()-started >= duration:
                raise ValueError("Mission time limit reached.")
            if cancel.is_set():
                raise Cancelled()

        def event(stage: str, status: str, message: str):
            if stage in run["nodes"]:
                run["nodes"][stage]=status
            if stage in run["stages"]:
                run["stages"][stage] = status
            run["events"].append({"seq":len(run["events"])+1,"stage": stage, "status": status, "message": message, "at": now()})
            checkpoint_data = run.get("checkpoints",[])
            if status in ("completed","paused","blocked","failed"):
                checkpoint_data.append(dict(stage=stage,status=status,seq=len(run["events"]),at=now()))
                run["checkpoints"]=checkpoint_data
            self.store.save_run(run)

        def begin(stage: str, message: str):
            nonlocal current_stage
            checkpoint()
            current_stage = stage
            event(stage, "running", message)

        def permitted(proposal: dict, stage: str) -> dict:
            """Leave protected files as they are, so the other fixes of the run can still be saved."""
            from .decisions import guarded
            kept = sorted(path for path in proposal if guarded(path, run.get("protected", [])))
            if kept:
                event(stage, "completed", "Left unchanged because you protected it: " + ", ".join(kept))
            return {path: text for path, text in proposal.items() if path not in kept}

        workflow = run["workflow"]
        changes = {}
        issues = []
        advisories = []  # Partial agent results: reported, but they never discard a verified candidate.
        try:
            if "candidate" in run:
                changes=run.pop("candidate")
                ai=None
                fix=False
                stages={n['stage']:n for n in run['plan']['nodes']}
            else:
                begin("intake", "Indexing the workspace snapshot")
                ai = Hosted(run) if run["model"] == MODEL else None
                if ai:
                    run["job_id"]=ai.job
                    ai.checkpoint = checkpoint
                    def progress(stage, number, total):
                        with ai.lock:
                            event(stage, "running", f"{stage.title()} batch {number}/{total}")
                    ai.progress = progress
                run["map"] = analysis.project_map(files)
                languages = sorted({item for path in files if (item := language(path)) is not None})
                run["metrics"] = {"files": len(files), "languages": languages,
                                  "connections": len(run["map"]["edges"])}
                event("intake", "completed", f"Indexed {len(files)} files across {len(languages)} languages")
                stages={n["stage"]:n for n in run["plan"]["nodes"]}
                def review(stage):
                    return analysis.architecture(run["map"]) if stage=="architecture" else analysis.findings(files,stage)
                for stage in plans.REVIEWS:
                    if stage not in stages:
                        run["stages"][stage]="skipped"
                for batch in plans.waves(run["plan"]):
                    tasks={}
                    for node in batch:
                        stage=node["stage"]
                        begin(stage, f"{stage.title()} agent started")
                        tasks[stage]=plans.POOL.submit(review,stage)
                    prior_notes=dict(run.get("ai_notes",{}))
                    for node in batch:
                        checkpoint()
                        stage=node["stage"]
                        current_stage=stage
                        try:
                            evidence=tasks[stage].result()
                        except ValueError:
                            if not node["optional"]:
                                raise
                            event(stage,"blocked","Optional review unavailable")
                            continue
                        run["findings"].extend(evidence)
                        if not ai:
                            event(stage,"completed",f"{len(evidence)} {stage} findings")
                    if ai:
                        futures = {}
                        for node in batch:
                            stage = node["stage"]
                            if run["stages"].get(stage) == "blocked":
                                continue
                            futures[stage] = plans.POOL.submit(ai.ask, stage, files, notes=prior_notes)
                        wait(futures.values())
                        errors = []
                        for stage, task in futures.items():
                            current_stage = stage
                            try:
                                task.result()
                            except IncompleteResponse as error:
                                # An interrupted worker leaves an unconfirmed hold at the gateway: stop paid stages.
                                serious = run.get("planner") or isinstance(error, InterruptedStage)
                                (issues if serious else advisories).append(str(error))
                                event(stage,"blocked",str(error))
                            except ValueError as error:
                                # A refused or unavailable agent keeps the other agents' results.
                                # Only an approved mission plan stops, because its outputs are required.
                                if run.get("planner"):
                                    errors.append((stage,error))
                                else:
                                    advisories.append(f"{stage}: {error}")
                                event(stage,"blocked",str(error))
                            else:
                                stats = run["coverage"][stage]
                                gaps = stats.get("gaps", [])
                                scope = (f"Reviewed the {stats['reviewed']} highest-priority of {stats['eligible']} source files"
                                         " (set ISLAM_REVIEW_BATCHES=0 to review all)" if stats.get("skipped")
                                         else f"{stats['eligible']} source files")
                                event(stage,"completed",f"{scope} in {stats['completed']} batches"
                                      + (f", {len(gaps)} skipped: " + "; ".join(gaps)[:600] if gaps else ""))
                                event(stage,"completed",run["ai_notes"][stage])
                        if errors:
                            current_stage, error = errors[0]
                            raise error
                fix=plans.enabled(stages.get("repair"),run["findings"])
                generate=plans.enabled(stages.get("tests"),run["findings"])
                if issues and (fix or generate):
                    if fix:
                        event("repair", "skipped", "Incomplete review. No edits requested.")
                    if generate:
                        event("tests", "skipped", "Checking original files without generated tests.")
                    fix = generate = False
                if fix or generate:
                    begin("repair","Preparing a candidate in the workspace snapshot")
                    if fix:
                        try:
                            changes=ai.ask("implement" if run.get("planner") else "repair",files) if ai else analysis.local_patch(files)
                        except (IncompleteResponse, ValueError) as error:
                            if run.get("planner") and not isinstance(error, IncompleteResponse):
                                raise
                            changes = {}
                            issues.append(str(error))
                            event("repair", "blocked", str(error))
                            generate = False
                            if "tests" in stages:
                                event("tests","skipped","No candidate. Checking original files instead.")
                        if run.get("planner") and not issues:
                            if not changes:raise ValueError("No implementation generated.")
                            run["focus"]=list(dict.fromkeys([*changes,*run["focus"]]))
                    if generate and (ai or not fix or run["plan"]["name"]!="repair"):
                        checkpoint()
                        current_stage = "tests"
                        if ai:
                            ai.changed = [path for path, value in changes.items() if files.get(path) != value]
                        try:
                            tests=ai.ask("tests",{**files,**changes}) if ai else analysis.syntax_test({**files,**changes})
                        except (IncompleteResponse, ValueError) as error:
                            if run.get("planner"):
                                if not isinstance(error, IncompleteResponse):
                                    raise
                                issues.append(str(error))
                            # Without a planner, generated tests are optional: keep the repair and continue.
                            tests = {}
                            event("tests", "blocked", str(error))
                        if run.get("planner") and not issues and not tests:raise ValueError("No new approved regression tests generated.")
                        if changes.keys() & tests.keys():
                            raise ValueError("Conflicting test and repair proposals.")
                        changes.update(tests)
                        if run["nodes"].get("tests") != "blocked":
                            event("tests","completed" if tests else "skipped",f"Proposed {len(tests)} test files")
                    elif generate:
                        event("tests","skipped","Local repair uses syntax verification")
                    changes = permitted({path: value for path, value in changes.items() if files.get(path) != value}, "repair")
                    run["attempts"] = int(bool(changes))
                    if run["stages"]["repair"] != "blocked":
                        event("repair", "completed" if changes else "skipped",
                          f"Prepared {len(changes)} proposed file changes" if changes else "No automatic change available")
                else:
                    run["stages"]["repair"] = "skipped"
                from .missions import recipe_files
                extra={} if issues else recipe_files(run["recipe"],files)
                if changes.keys() & extra.keys():
                    raise ValueError("Recipe conflict")
                changes.update(extra)
                if extra:
                    event("repair","completed",f"Prepared {len(extra)} template files")
                    run["attempts"]=1
                if run.get("pause") and not issues:
                    run.update(status="paused",candidate=changes)
                    event("verify","paused","Candidate saved. Resume to verify.")
                    return
            if issues:
                changes = {}
            if changes and run.get("limits"):
                from .decisions import protect
                with self.store.connection() as db:
                    protect(db,run["project_id"],changes)
            begin("verify", "Measuring baseline and proposed change")
            original_checks = verify(files, run["tests_requested"])
            run["checks"]["before"] = original_checks
            checkpoint()
            combined = checked_files({**files, **changes})
            candidate_checks = verify(combined, run["tests_requested"]) if changes else original_checks
            # Retry only regressions: checks the candidate fails that the original passed or did not have.
            # A suite that already failed before any change is reported, not "repaired" by rewriting code.
            # Syntax checks are per file and always worth retrying; only test suites can fail for outside reasons.
            failed_before = {item["name"] for item in original_checks
                             if item["status"] == "failed" and item["name"] not in files}
            def regressions(checks):
                return [item for item in checks if item["status"] == "failed" and item["name"] not in failed_before]
            while changes and regressions(candidate_checks) and run["attempts"] < run["plan"]["max_attempts"]:
                checkpoint()
                if ai:
                    ai.changed = [path for path, value in changes.items() if files.get(path) != value]
                feedback = "\n".join(f"{item['name']}: {item['output']}" for item in regressions(candidate_checks))
                if run["model"] == "local" and fix:
                    correction = analysis.local_patch(combined)
                elif run["model"] != "local":
                    try:
                        correction = ai.ask(f"retry{run['attempts']}", combined, feedback)
                    except (IncompleteResponse, ValueError) as error:
                        # Keep the reviewed candidate for the user. A failed correction never discards it.
                        event("repair", "blocked", f"Correction attempt incomplete ({error}). Kept the previous candidate.")
                        break
                else:
                    break
                correction = permitted({path: value for path, value in correction.items() if combined.get(path) != value}, "repair")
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
            if run.get("planner") and not issues and not set(run["outputs"]) <= changes.keys():
                raise ValueError("Some approved output files were not generated.")
            failed = sum(item["status"] == "failed" for item in candidate_checks)
            blocked = sum(item["status"] == "blocked" for item in candidate_checks)
            passed = sum(item["status"] == "passed" for item in candidate_checks)
            original = quality.inspect_snapshot(files)
            run["snapshots"] = {"before": original, "after": quality.inspect_snapshot(combined) if changes else original}
            run["metrics"].update(passed=passed, failed=failed, blocked=blocked)
            if ai and plans.enabled(stages.get("judge"),run["findings"],failed,quality.score(run["snapshots"]["after"],candidate_checks)):
                checkpoint()
                event("verify", "running", "Reviewing candidate and local checks")
                current_stage = "judge"
                context = "Repair incomplete. Evaluate original source only. " if issues else ""
                try:
                    ai.ask("judge", combined, context + str(run["metrics"]))
                except (IncompleteResponse, ValueError) as error:
                    # The judge is advisory. Keep the verified candidate instead of discarding it.
                    (issues if run.get("planner") else advisories).append(f"judge: {error}")
                    event("judge", "blocked", str(error))
                else:
                    event("judge", "completed", run["ai_notes"]["judge"])
            elif "judge" in stages:
                event("judge","skipped","Hosted judge disabled or condition not met")
            missing_suite=run.get("planner") and run["tests_requested"] and any(item["name"]=="Project test suite" and item["status"]=="skipped" for item in candidate_checks)
            # An agent that could not finish never reports "completed", but its partial results are kept.
            run["status"] = "needs_review" if failed or blocked or missing_suite or issues or advisories else "completed"
            run["quality"] = quality.evaluate(run)
            run["quality"]["reasons"][:0] = issues + advisories
            already = failed - len(regressions(candidate_checks))
            event("verify", "failed" if failed else "blocked" if blocked else "completed",
                  f"{passed} passed, {failed} failed, {blocked} blocked"
                  + (f". {already} of the failures already failed before any change." if already else ""))
            if issues:
                event("summary","blocked",issues[0]+" Local checks recorded. No changes applied.")
            elif advisories:
                event("summary","completed","All results kept. Notes: " + "; ".join(advisories)[:600])
        except IncompleteResponse as error:
            run["status"] = "needs_review"
            run["changes"] = []
            run["quality"] = quality.evaluate(run)
            run["quality"]["reasons"].insert(0, str(error))
            event(current_stage or "run", "blocked", str(error))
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
            run["active_seconds"]=run.get("active_seconds",0)+time.monotonic()-started
            run["metrics"]["elapsed_ms"] = round(run["active_seconds"] * 1000)
            for key,val in run['nodes'].items():
                if val in ('pending','running'):
                    run['nodes'][key]='cancelled' if run['status']=='cancelled' else 'skipped'
            self.store.save_run(run)
            with self.lock:
                self.cancellations.pop(run["id"], None)

