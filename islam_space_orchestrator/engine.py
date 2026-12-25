"""The shared orchestration engine and its evidence ledger."""

from concurrent.futures import ThreadPoolExecutor, wait
from copy import deepcopy
from pathlib import Path
import sqlite3
from threading import Event, Lock
import time

from filelock import FileLock, Timeout

from . import analysis, quality, plans, runners
from .runners import verify
from .access import MODEL
from .hosted import Hosted, IncompleteResponse, InterruptedStage
from .messages import explain
from .sources import LANGUAGES, checked_files, language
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
        self.claims: dict[str, FileLock] = {}
        self.lock = Lock()
        self.following = Lock()
        self.close_abandoned()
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

    def claim(self, identifier: str) -> FileLock:
        """A lock that the system lets go of when this program ends, however it ends."""
        folder = self.store.database.parent / "active"
        folder.mkdir(exist_ok=True)
        return FileLock(str(folder / f"{identifier}.lock"), timeout=0, thread_local=False)

    def try_tests(self, run, files, changes, tests):
        """Run the tests that the AI has just written, when Docker is ready. Tests that fail on the repaired code are left out."""
        from .account import read_choices
        if (run.get("planner") or run["tests_requested"] or runners.available_checks(files)
                or read_choices(self.store.database.parent).get("docker") is False):
            return tests, ""  # The project's own tests, or the person's choice, decide.
        candidate = {**files, **changes, **tests}
        if not runners.tests_ready(candidate, run["project_id"])[0]:
            return tests, ""
        results = runners.run_suites(candidate)
        if any(item["status"] == "failed" for item in results):
            return {}, "The new tests did not pass on the repaired code, so they were left out"
        run["tests_requested"] = all(item["status"] == "passed" for item in results)
        return tests, ""

    def release(self, identifier: str):
        with self.lock:
            self.cancellations.pop(identifier, None)
            held = self.claims.pop(identifier, None)
        if held:
            held.release()
            Path(held.lock_file).unlink(missing_ok=True)

    def close_abandoned(self):
        """End the runs whose program was closed or stopped, so that they do not look active forever."""
        for identifier in self.store.unfinished():
            if identifier in self.cancellations:
                continue
            held = self.claim(identifier)
            try:
                held.acquire()
            except Timeout:
                continue  # Another window is still working on it.
            try:
                self.store.abandon(identifier, "The app was closed before this analysis finished. Nothing was changed.")
            finally:
                held.release()
                Path(held.lock_file).unlink(missing_ok=True)

    def stop(self):
        """Stop what is running and wait for its last step."""
        with self.lock:
            for signal in self.cancellations.values():
                signal.set()
        self.executor.shutdown(wait=True)

    def switch(self, root: Path):
        """Point this running session at another account's workspace. Everything shares this store."""
        from .workspace import Workspace
        self.store.open(root)
        Workspace(self.store)  # Creates the disk journal in the new workspace.
        self.profile_root = self.local_root = root
        self.close_abandoned()
        self.seed()

    def follow(self) -> bool:
        """Use the account that another window chose. True when it changed. An analysis finishes first."""
        from .store import state_directory
        with self.following:
            root = state_directory()
            if self.switching or not self.local_root or self.local_root == root or self.busy():
                return False
            self.switching = True
            try:
                self.switch(root)
            finally:
                self.switching = False
            return True

    def overview(self) -> dict:
        self.close_abandoned()
        data = self.store.overview()
        data["workflows"] = WORKFLOWS
        data["checked"] = sorted(LANGUAGES)  # File endings that the agents read. Other files are only stored.
        data["stages"] = [{"id": key, "title": title, "description": description}
                          for key, title, description in STAGES]
        return data

    def start(self, project_id: str, workflow: str, goal: str, model: bool,
              tests: bool, *, background: bool = True, plan=None, version=None,run_id=None,recipe="analysis",pause=False,focus=None,limits=None,mission=None) -> dict:
        if workflow not in WORKFLOWS:
            raise ValueError("Choose a supported workflow.")
        from .store import state_directory
        if self.local_root and self.local_root!=state_directory():
            raise ValueError("The account was changed in another window. Close this and try again.")
        project = self.store.project(project_id)
        if version is not None and version!=project["version"]:
            raise ValueError("The project changed in the meantime. Start again to use the newest version.")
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
        cancel = self.begin(record["id"])
        try:
            self.store.save_run(record)
        except Exception:
            self.release(record["id"])
            raise
        if background:
            self.executor.submit(self.execute, deepcopy(record), project["files"], cancel)
            return record
        self.execute(record, project["files"], cancel)
        return self.store.run(record["id"])

    def begin(self, identifier: str) -> Event:
        cancel, held = Event(), self.claim(identifier)
        try:
            held.acquire()
        except Timeout:
            raise ValueError("This run is already active in another window.") from None
        with self.lock:
            self.cancellations[identifier], self.claims[identifier] = cancel, held
        return cancel

    def resume_candidate(self,identifier):
        """Claim a confirmed proposal once. No new AI call is allowed on this path."""
        from .store import Conflict
        cancel=self.begin(identifier)
        try:
            with self.store.connection(True) as db:
                run=self.store.read(db,'runs',identifier)
                project=self.store.read(db,'projects',run['project_id'])
                if run['status']!='paused' or project['version']!=run['base_version']:
                    raise Conflict('Cannot resume a stale or active proposal.')
                run.update(status='queued',finished=None,pause=False)
                self.store.write(db,'runs',run)
        except Exception:
            self.release(identifier)
            raise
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
                raise ValueError("The time limit of this plan is reached.")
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

        def refused():
            """The account was refused before any AI work was done, so nothing of it is worth keeping."""
            return (ai and ai.denial and not run.get("planner") and not run["ai_cost"]
                    and not any(stats["completed"] for stats in run["coverage"].values()))

        def fall_back():
            """Finish as a complete free check. A refused account never gets less than a person without one."""
            nonlocal ai
            started = run.get("usage_unconfirmed")  # The access ended while the AI was already working.
            run["notice"] = ("AI could not finish. " if started else "AI was not used. ") + ai.denial
            run["model"] = "local"
            for key in ("ai_notes", "ai_cost", "ai_tokens", "coverage", *(() if started else ("sent",))):
                run.pop(key, None)
            if not started:
                run["model_calls"] = 0
            ai = None
            advisories.clear()
            event("run", "blocked", run["notice"] + " The free local check does the work instead.")

        ai = None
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
                begin("intake", "Reading the project")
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
                event("intake", "completed", f"Read {quality.count(len(files), 'file')} in {quality.count(len(languages), 'language')}")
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
                            event(stage,"completed",quality.count(len(evidence), f"{stage} finding"))
                    if ai:
                        futures = {}
                        for node in batch:
                            stage = node["stage"]
                            if run["stages"].get(stage) == "blocked":
                                continue
                            futures[stage] = plans.POOL.submit(ai.ask, stage, files, notes=prior_notes)
                        wait(futures.values())
                        if refused():
                            fall_back()
                            for stage in futures:
                                found = sum(item["category"] == stage for item in run["findings"])
                                event(stage, "completed", quality.count(found, f"{stage} finding"))
                            futures = {}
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
                                scope = (f"Read {stats['reviewed']} of {quality.count(stats['eligible'], 'file')}, the most important ones first"
                                         " (ISLAM_REVIEW_BATCHES=0 reads all)" if stats.get("skipped")
                                         else f"Read {quality.count(stats['eligible'], 'file')}")
                                event(stage,"completed",f"{scope}, in {quality.count(stats['completed'], 'part')}"
                                      + (f", {len(gaps)} skipped: " + "; ".join(gaps)[:600] if gaps else ""))
                                event(stage,"completed",run["ai_notes"][stage])
                        if errors:
                            current_stage, error = errors[0]
                            raise error
                fix=plans.enabled(stages.get("repair"),run["findings"])
                generate=plans.enabled(stages.get("tests"),run["findings"])
                if issues and (fix or generate):
                    if fix:
                        event("repair", "skipped", "The review did not finish, so nothing was changed.")
                    if generate:
                        event("tests", "skipped", "The review did not finish, so no tests were written.")
                    fix = generate = False
                if fix or generate:
                    begin("repair","Preparing the fixes")
                    if fix:
                        try:
                            changes=ai.ask("implement" if run.get("planner") else "repair",files) if ai else analysis.local_patch(files)
                        except (IncompleteResponse, ValueError) as error:
                            if run.get("planner") and not isinstance(error, IncompleteResponse):
                                raise
                            if refused():
                                fall_back()
                                changes = analysis.local_patch(files)
                            elif not run.get("planner") and (free := analysis.local_patch(files)):
                                # The AI repair failed, or the account was refused in the middle. The free repair still helps.
                                advisories.append(str(error) if str(error).startswith("repair") else f"repair: {error}")
                                event("repair", "running", f"{advisories[-1]} The free fix is used instead.")
                                changes = free
                            else:
                                changes = {}
                                issues.append(str(error))
                                event("repair", "blocked", str(error))
                                generate = False
                                if "tests" in stages:
                                    event("tests","skipped","There is no fix to test.")
                        if run.get("planner") and not issues:
                            if not changes:raise ValueError("The AI did not write any code for this plan. Try again, or describe it in other words.")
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
                            if refused():
                                fall_back()
                                tests = analysis.syntax_test({**files, **changes})
                            else:
                                event("tests", "blocked", str(error))
                        if run.get("planner") and not issues and not tests:raise ValueError("The AI did not write the tests of this plan. Try again.")
                        if changes.keys() & tests.keys():
                            raise ValueError("The fixes and the new tests change the same file. Nothing was used. Try again.")
                        tests, left_out = self.try_tests(run, files, changes, tests) if ai and tests else (tests, "")
                        run["new_tests"] = sorted(tests)
                        changes.update(tests)
                        if run["nodes"].get("tests") != "blocked":
                            event("tests","completed" if tests else "skipped",
                                  f"Proposed {len(tests)} test file{'' if len(tests) == 1 else 's'}" if tests else left_out or "No test was written for this code")
                    elif generate:
                        event("tests","skipped","The free fix is checked with syntax checks")
                    changes = permitted({path: value for path, value in changes.items() if files.get(path) != value}, "repair")
                    run["attempts"] = int(bool(changes))
                    if run["stages"]["repair"] != "blocked":
                        event("repair", "completed" if changes else "skipped",
                          (f"Proposed {quality.count(len(changes), 'changed file')}" if changes else "No automatic change available")
                          + "".join(". " + gap for gap in (run.get("coverage") or {}).get("repair", {}).get("gaps", []))[:600])
                else:
                    run["stages"]["repair"] = "skipped"
                from .missions import recipe_files
                extra={} if issues else recipe_files(run["recipe"],files)
                if changes.keys() & extra.keys():
                    raise ValueError("The template and the fixes change the same file. Nothing was used.")
                changes.update(extra)
                if extra:
                    event("repair","completed",f"Wrote {quality.count(len(extra), 'file')} from the template")
                    run["attempts"]=1
                if run.get("pause") and not issues:
                    run.update(status="paused",candidate=changes)
                    event("verify","paused","The fixes are ready. Continue to check them.")
                    return
            if issues:
                changes = {}
            if changes and run.get("limits"):
                from .decisions import protect
                with self.store.connection() as db:
                    protect(db,run["project_id"],changes)
            begin("verify", "Checking the code before and after the fixes")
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
                        event("repair", "blocked", f"The next try did not finish ({error}). The earlier fixes are kept.")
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
            original = quality.inspect_snapshot(files)

            def record():
                """Save the changes and their checks. Returns the number of failed, blocked and passed checks."""
                run["checks"]["after"] = candidate_checks
                run["changes"] = [
                    {"path": path, "before": files.get(path), "after": value,
                     "diff": analysis.diff_for(path, files.get(path), value)}
                    for path, value in sorted(changes.items()) if files.get(path) != value
                ]
                run["snapshots"] = {"before": original, "after": quality.inspect_snapshot(combined) if changes else original}
                counts = {state: sum(item["status"] == state for item in candidate_checks) for state in ("failed", "blocked", "passed")}
                run["metrics"].update(counts)
                return tuple(counts.values())

            failed, blocked, passed = record()
            if run.get("planner") and not issues and not set(run["outputs"]) <= changes.keys():
                raise ValueError("The AI did not write all the files of this plan. Try again.")
            if ai and plans.enabled(stages.get("judge"),run["findings"],failed,quality.score(run["snapshots"]["after"],candidate_checks)):
                checkpoint()
                event("verify", "running", "Reviewing the fixes and the checks")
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
                    # What the final review still sees goes back to FIXER, at most twice. The checks decide if a correction stays.
                    while (fix and changes and not issues and (quality.doubts(run) or quality.loose(run))
                           and run["attempts"] < min(3, run["plan"]["max_attempts"])):
                        checkpoint()
                        current_stage = "repair"
                        event("repair", "running", "Correcting what the final AI review still sees")
                        ai.changed = [path for path, value in changes.items() if files.get(path) != value]
                        signs = "".join(f"{path}:{line} {sentence}\n" for path, line, sentence in quality.loose(run))
                        try:
                            correction = ai.ask(f"retry{run['attempts']}", combined, signs + run["ai_notes"]["judge"], notes={})
                            outcome = "The final AI review needed no other change"
                        except (IncompleteResponse, ValueError) as error:
                            correction, outcome = {}, f"The correction did not finish ({error}). The earlier fixes are kept"
                        correction = permitted({path: value for path, value in correction.items() if combined.get(path) != value}, "repair")
                        corrected = {}
                        if correction:
                            event("verify", "running", "Checking the correction")
                            corrected = checked_files({**combined, **correction})
                            second_checks = verify(corrected, run["tests_requested"])
                            if len(regressions(second_checks)) > len(regressions(candidate_checks)):
                                corrected, outcome = {}, "The correction broke a check, so it was left out. The earlier fixes are kept"
                        if corrected:
                            changes.update(correction)
                            combined, candidate_checks = corrected, second_checks
                            run["attempts"] += 1
                            failed, blocked, passed = record()
                            outcome = f"Corrected {quality.count(len(correction), 'file')} after the final AI review"
                        event("repair", "completed", outcome)
                        if not corrected:
                            break
                        first_note, read_again = run["ai_notes"]["judge"], False
                        try:
                            if ai.can_ask_again("judge"):
                                event("judge", "running", "Reviewing the correction")
                                ai.ask("judge", combined, str(run["metrics"]), again=True,
                                       notes={key: text for key, text in run["ai_notes"].items() if key != "judge"})
                                read_again = True
                        except (IncompleteResponse, ValueError):
                            pass
                        if not read_again:
                            run["ai_notes"]["judge"] = f"{quality.OLDER}\n\n{first_note}"
                        event("judge", "completed", run["ai_notes"]["judge"])
                        if not read_again:
                            break
            elif "judge" in stages:
                event("judge","skipped","The final AI review was not needed" if ai else "The final AI review needs AI")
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
                event("summary","blocked",issues[0]+" The local checks ran. Nothing was changed.")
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
            event(current_stage or "run", "cancelled", "Stopped. Nothing was changed.")
        except (ValueError, OSError, sqlite3.Error) as error:
            run["status"] = "failed"
            event(current_stage or "run", "failed", explain(error))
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
            try:
                self.store.save_run(run)
            finally:  # Without this, a full disk would leave the app busy for ever.
                self.release(run["id"])

