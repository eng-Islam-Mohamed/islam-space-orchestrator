"""The single owner of disk-write authorization for linked folders."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import stat

from filelock import FileLock, Timeout

from .. import environments, quality, runners
from ..analysis import diff_for
from ..decisions import active, protect, records
from ..store import Conflict, Store, new_id, now
from . import filesystem as fs, journal, manifest, policy

PREVIEW_SECONDS = 600
PAIRING_SECONDS = 900
LABELS = {"snapshot_only": "Copy only", "linked": "Linked", "changed_on_disk": "Changed on disk",
          "snapshot_edited": "Snapshot edited", "detached": "Detached", "recovery_required": "Recovery required"}
UNSAVED = ("First save or close these files in your editor. The app cannot see changes that you did not save there, "
           "and other programs can still change the folder.")
DISABLED = "Direct disk editing is disabled on this device (ISLAM_DISABLE_DISK_WRITES)."


class RecoveryRequired(Conflict):
    """An interrupted disk transaction must be reconciled first."""


def interrupted(project: str) -> str:
    return ("An earlier disk change was interrupted. Choose Recover in the app, or run: "
            f"islam space orchestrator workspace recover {project}")


class VerificationFailed(ValueError):
    """The candidate did not pass the checks required for a disk write."""


class Denied(ValueError):
    """The explicit confirmation was missing or did not match."""


class Crash(BaseException):
    """Test hook that stops a transaction like a killed process. Never caught here."""


def disabled() -> bool:
    return os.environ.get("ISLAM_DISABLE_DISK_WRITES", "").strip().lower() in {"1", "true", "yes", "on"}


def later(seconds: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat(timespec="milliseconds")


def files(count: int) -> str:
    return f"{count} file" + ("" if count == 1 else "s")


def counts(diff: str) -> tuple[int, int]:
    lines = diff.splitlines()
    return (sum(x.startswith("+") and not x.startswith("+++") for x in lines),
            sum(x.startswith("-") and not x.startswith("---") for x in lines))


class Workspace:
    def __init__(self, store: Store, verifier=None):
        self.store = store
        self.verifier = verifier or runners.verify
        self.fault = None
        journal.migrate(store)

    # Read from the store each time: signing in moves a running session to another workspace.
    @property
    def state(self) -> Path:
        return self.store.database.parent

    @property
    def locks(self) -> Path:
        return (self.state.parent.parent if self.state.parent.name == "profiles" else self.state) / "locks"

    @property
    def backups(self) -> Path:
        return self.state / "workspace-backups"

    # ----- shared helpers -------------------------------------------------

    def hit(self, point: str):
        if self.fault:
            self.fault(point)

    def lock(self, root: Path) -> FileLock:
        """Serialize every disk operation on a volume, across processes and profiles."""
        self.locks.mkdir(parents=True, exist_ok=True)
        return FileLock(self.locks / f"volume-{os.stat(root).st_dev}.lock", timeout=15)

    def locked(self, root: Path):
        try:
            return self.lock(root).acquire()
        except Timeout:
            raise Conflict("Another disk operation is running on this drive. Try again shortly.") from None

    @staticmethod
    def policy(db, project: str) -> str:
        rules = active(records(db, project, "memory"))
        text = json.dumps(sorted((i["id"], i["kind"], i["text"], i.get("revision", 0)) for i in rules))
        return hashlib.sha256(text.encode()).hexdigest()

    @staticmethod
    def root(binding: dict) -> Path:
        root = Path(binding["root"])
        try:
            info = os.lstat(root)
        except FileNotFoundError:
            raise Conflict("The linked folder is missing. Link it again.") from None
        if manifest.linked(info) or manifest.identity(os.stat(root)) != binding["identity"]:
            raise Conflict("The linked folder was moved or replaced. Link it again.")
        return root

    def linked_binding(self, db, project: str) -> dict:
        binding = journal.binding_for(db, project)
        if not binding or binding["state"] != "linked":
            raise ValueError("Disk actions need a linked local folder. This project is a snapshot only.")
        if any(t["status"] in journal.PENDING for t in journal.transactions(db, binding["id"])):
            raise RecoveryRequired(interrupted(project))
        return binding

    def save(self, record: dict, **fields):
        record.update(fields)
        with self.store.connection(write=True) as db:
            journal.save_transaction(db, record)

    def backup(self, op: dict) -> bytes | None:
        if not op.get("backup"):
            return None
        try:
            data = (self.backups / op["backup"]).read_bytes()
        except OSError:
            return None
        return data if manifest.digest(data) == op["before_sha"] else None

    def entry(self, root: Path, path: str, data: bytes) -> dict:
        meta, _ = manifest.describe(data)
        info = os.stat(root.joinpath(*path.split("/")))
        meta.update(mode=stat.S_IMODE(info.st_mode), identity=manifest.identity(info), links=info.st_nlink)
        return meta

    # ----- link, status, refresh, unlink -----------------------------------

    def inspect(self, location: str) -> dict:
        """Read-only summary used for the link confirmation."""
        root = policy.validate_root(location)
        entries, _, skipped = manifest.scan(root)
        return {"root": str(root), "name": root.name, "files": len(entries), "skipped": skipped}

    def link(self, location: str) -> dict:
        if disabled():
            raise ValueError(DISABLED)
        root = policy.validate_root(location)
        entries, files, skipped = manifest.scan(root)
        ident = manifest.identity(os.stat(root))
        record = {"id": new_id(), "name": root.name, "source": "linked", "label": "Linked local folder",
                  "updated": now(), "version": 1, "files": files}
        binding = {"id": new_id(), "project": record["id"], "owner": str(self.state), "root": str(root),
                   "name": root.name, "identity": ident, "revision": 1, "manifest": entries,
                   "digest": manifest.manifest_digest(entries), "state": "linked", "created": now(),
                   "updated": now(), "skipped": skipped}
        with self.store.connection(write=True) as db:
            for item in journal.bindings(db):
                other = Path(item["root"])
                if item["state"] == "linked" and item["identity"] == ident and os.path.normcase(str(other)) == os.path.normcase(str(root)):
                    existing = item["project"]
                    break
                if item["state"] == "linked" and (item["identity"] == ident or policy.inside(root, other)
                                                  or policy.inside(other, root)):
                    raise Conflict(f"This folder overlaps linked project {item['project']}. Unlink it first.")
            else:
                existing = None
                Store.write(db, "projects", record)
                journal.put(db, "ws_bindings", binding, project=record["id"])
        # The same folder linked again selects its existing project instead of failing.
        return {**self.status(existing or record["id"]), "existing": bool(existing)}

    def status(self, project: str) -> dict:
        record = self.store.project(project)
        with self.store.connection() as db:
            binding = journal.binding_for(db, project)
            history = journal.transactions(db, binding["id"]) if binding else []
        if not binding:
            return {"project_id": project, "state": "snapshot_only", "label": LABELS["snapshot_only"],
                    "eligible": False, "disabled": disabled(),
                    "detail": "Opened as a copy, so your folder stays untouched. Open its folder to save fixes back to it."}
        result = {"project_id": project, "binding_id": binding["id"], "root": binding["root"],
                  "name": binding["name"], "revision": binding["revision"], "files": len(binding["manifest"]),
                  "skipped": binding["skipped"], "disabled": disabled(), "changed": [],
                  "transactions": [self.summary(t) for t in history[:20]]}

        def done(state, detail=""):
            result.update(state=state, label=LABELS[state], detail=detail,
                          eligible=state == "linked" and not disabled())
            return result

        if binding["state"] == "detached":
            return done("detached", "The folder was disconnected. Only the copy kept here is used now.")
        if any(t["status"] in journal.PENDING for t in history):
            return done("recovery_required", "An interrupted disk change needs recovery before any new write.")
        try:
            root = self.root(binding)
            entries, _, _ = manifest.scan(root)
        except (Conflict, ValueError, OSError) as error:
            return done("changed_on_disk", str(error))
        if record["version"] != binding["revision"]:
            return done("snapshot_edited", "The copy kept here has edits your folder does not have. Read the folder again before saving.")
        if manifest.manifest_digest(entries) != binding["digest"]:
            old = binding["manifest"]
            result["changed"] = sorted({p for p in entries.keys() | old.keys()
                                        if entries.get(p, {}).get("sha") != old.get(p, {}).get("sha")})
            return done("changed_on_disk", "Files in your folder changed since it was read. Read it again before saving.")
        return done("linked", "Ready. Fixes from a completed analysis can be saved here.")

    @staticmethod
    def summary(record: dict) -> dict:
        return {key: record.get(key) for key in ("id", "run_id", "kind", "status", "created", "finished", "parent",
                                                 "rolled_back", "problems", "error")} | {
            "files": [{"path": op["path"], "kind": op["kind"]} for op in record["operations"]]}

    def refresh(self, project: str, replace_snapshot: bool = False) -> dict:
        self.store.project(project)
        with self.store.connection() as db:
            binding = self.linked_binding(db, project)
        root = self.root(binding)
        with self.locked(root):
            entries, files, skipped = manifest.scan(root)
            with self.store.connection(write=True) as db:
                record = Store.read(db, "projects", project)
                binding = self.linked_binding(db, project)
                if record["version"] != binding["revision"] and not replace_snapshot:
                    raise Conflict("The snapshot has edits that are not on disk. Confirm replacing them "
                                   "with the folder contents, or export them as a patch first.")
                record.update(files=files, version=record["version"] + 1, updated=now())
                binding.update(manifest=entries, digest=manifest.manifest_digest(entries),
                               revision=record["version"], skipped=skipped, updated=now())
                Store.write(db, "projects", record)
                journal.put(db, "ws_bindings", binding, project=project)
        return self.status(project)

    def unlink(self, project: str) -> dict:
        with self.store.connection(write=True) as db:
            binding = self.linked_binding(db, project)
            binding.update(state="detached", updated=now())
            journal.put(db, "ws_bindings", binding, project=project)
        return self.status(project)

    def saved(self, run: dict) -> bool:
        """Whether this run's fixes are in the linked folder now."""
        with self.store.connection() as db:
            binding = journal.binding_for(db, run["project_id"])
            return any(t["run_id"] == run["id"] and t["kind"] == "write" and t["status"] == "committed"
                       and not t.get("rolled_back") for t in journal.transactions(db, binding["id"])) if binding else False

    def history(self, project: str) -> list[dict]:
        self.store.project(project)
        with self.store.connection() as db:
            binding = journal.binding_for(db, project)
            return [self.summary(t) for t in journal.transactions(db, binding["id"])] if binding else []

    # ----- preview ---------------------------------------------------------

    def preview(self, run_id: str) -> dict:
        """Read-only. Verify the exact candidate in isolation and describe every disk operation."""
        if disabled():
            raise ValueError(DISABLED)
        run = self.store.run(run_id)
        pid = run["project_id"]
        with self.store.connection() as db:
            record = Store.read(db, "projects", pid)
            binding = self.linked_binding(db, pid)
            rules = self.policy(db, pid)
        root = self.root(binding)
        ops, _ = self.write_plan(run, record, binding, root)
        with self.store.connection() as db:
            protect(db, pid, [op["path"] for op in ops])
        written = {op["path"] for op in ops}  # The checks run on the files as they will be in the folder.
        candidate = {**record["files"], **{c["path"]: c["after"] for c in run["changes"] if c["path"] in written}}
        checks = self.verifier(candidate, True)
        suite = [name for name, _, _ in runners.available_checks(candidate)]
        snapshots = {"before": quality.inspect_snapshot(record["files"]), "after": quality.inspect_snapshot(candidate)}
        states = {c["name"]: c for c in checks if c["name"] in suite}
        known = run["checks"]["before"]
        if any(c["status"] == "failed" for c in states.values()) and not states.keys() <= {c["name"] for c in known}:
            known = self.verifier(record["files"], True)  # Did these tests fail before the changes too?
        proof = {"status": "completed", "tests_requested": bool(suite), "snapshots": snapshots, "checks": {"before": known, "after": checks}}
        gate = quality.evaluate(proof)
        # Problems that were already in the folder never stop an improvement. New ones and a lower grade do.
        failing = quality.broken(proof)
        blockers = [f"{name} did not pass. {'They' if name in suite else 'It'} did not fail before these changes." for name in failing]
        added, old = quality.added(snapshots["before"], snapshots["after"])
        if added:
            blockers.append(f"The changes add {quality.count(added, 'serious problem')} to your code.")
        elif gate["after"] < min(gate["before"], gate["minimum"]):
            blockers.append(f"The grade would go down from {gate['before']} to {gate['after']}.")
        notes = [UNSAVED]
        if left := [c["path"] for c in run["changes"] if c["path"] not in written]:
            notes.append(f"Not saved, because the app never writes this kind of file: {', '.join(left)}. "
                         "Copy these changes yourself, or export them as a patch.")
        waiting = [name for name in suite if states.get(name, {}).get("status") not in {"passed", "failed"}]
        if waiting:
            why = runners.tests_ready(candidate, pid)[1] if self.verifier is runners.verify else ""
            notes.append("The project's own tests did not run, so nothing proves that the code still works. "
                         "Run them yourself after saving. " + why)
        if any(c["status"] == "failed" and name not in failing for name, c in states.items()):
            notes.append("The project's own tests already failed before these changes, so they cannot confirm them.")
        if old:
            notes.append(f"{quality.count(old, 'serious problem')} {'was' if old == 1 else 'were'} already in your code. "
                         f"These changes do not fix {'it' if old == 1 else 'them'}.")
        if not any(c["status"] in {"passed", "failed"} for c in checks):
            notes.append("The app has no automatic check for these files. Read the changes before you save them.")
        elif not suite:
            notes.append("This project has no tests that the app can run. Only the syntax was checked, so nothing proves that the code works as you want.")
        try:
            needs = environments.requirements(candidate) and not environments.image_for(candidate)
        except ValueError as error:
            needs, notes = False, [*notes, str(error)]
        if needs:
            notes.append("requirements.txt lists packages that the default test image lacks. Approve an "
                         "environment with: islam space orchestrator workspace deps " + pid)
        preview = {"id": new_id(), "op": "write", "binding": binding["id"], "project_id": pid,
                   "owner": str(self.state), "run_id": run_id, "project_version": record["version"],
                   "manifest": binding["digest"], "policy": rules, "operations": ops,
                   "candidate": manifest.digest(json.dumps([(o["path"], o["after_sha"]) for o in ops]).encode()),
                   "checks": checks, "gate": gate, "suite": suite, "functional": bool(suite) and all(c["status"] == "passed" for c in states.values()) and not waiting,
                   "eligible": not blockers, "blockers": blockers, "notes": notes,
                   "root": binding["root"], "folder": binding["name"],
                   "confirmation": f"Write {files(len(ops))} to {binding['name']}",
                   "created": now(), "expires": later(PREVIEW_SECONDS)}
        with self.store.connection(write=True) as db:
            journal.put(db, "ws_previews", preview, binding=binding["id"])
        return preview

    def write_plan(self, run: dict, record: dict, binding: dict, root: Path) -> tuple[list, dict]:
        """Derive destinations from the approved run only. Return operations and their exact bytes."""
        if not quality.savable(run):
            raise Conflict(quality.unsavable(run))
        if not run["changes"]:
            raise ValueError("This run has no proposed changes.")
        if run.get("application"):
            raise Conflict("This run was applied to the snapshot. Start a fresh run on the linked folder.")
        if not record["version"] == run["base_version"] == binding["revision"]:
            raise Conflict("The snapshot no longer matches the linked folder. Refresh and start a new run.")
        if run["created"] < binding["created"]:
            raise Conflict("This run predates the folder link. Start a new run.")
        entries, _, _ = manifest.scan(root)
        if manifest.manifest_digest(entries) != binding["digest"]:
            raise Conflict("Files changed on disk since the last scan. Refresh the link and start a new run.")
        lowered = {p.casefold() for p in entries}
        ops, payload, refused = [], {}, []
        for change in run["changes"]:
            try:
                path = policy.writable(change["path"])
            except ValueError as error:  # One file that the app never writes does not stop the others.
                refused.append(error)
                continue
            if change["after"] is None:
                raise ValueError("Deleting files is not supported in this release.")
            if record["files"].get(path) != change["before"]:
                raise Conflict(f"{path} no longer matches the run baseline.")
            if path in entries:
                meta = entries[path]
                policy.resolve_target(root, path, exists=True)
                kind, before, mode = "modify", meta["sha"], meta["mode"]
                old = manifest.read_stable(root.joinpath(*path.split("/")))[0]
                if manifest.digest(old) != before:
                    raise Conflict("Files changed on disk since the last scan. Refresh the link and start a new run.")
            else:
                if change["before"] is not None or path.casefold() in lowered:
                    raise Conflict(f"{path} conflicts with an existing file.")
                policy.resolve_target(root, path, exists=False)
                meta, kind, before, mode, old = manifest.new_file_meta(entries), "create", None, None, None
            data = manifest.encode(change["after"], meta, old)
            added, removed = counts(change["diff"])
            payload[path] = data
            ops.append({"path": path, "kind": kind, "before_sha": before, "after_sha": manifest.digest(data),
                        "mode": mode, "newline": meta["newline"], "bom": meta["bom"],
                        "added": added, "removed": removed, "diff": change["diff"]})
        if not ops:
            raise refused[0]
        return ops, payload

    # ----- commit ------------------------------------------------------------

    def claimable(self, preview_id: str, kind: str) -> tuple[dict, dict | None]:
        with self.store.connection() as db:
            preview = journal.get(db, "ws_previews", preview_id)
            used = db.execute("SELECT used FROM ws_previews WHERE id = ?", (preview_id,)).fetchone()[0]
            if preview["op"] != kind:
                raise ValueError("This preview is for a different operation.")
            if used:
                existing = next((t for t in journal.transactions(db, preview["binding"])
                                 if t.get("preview") == preview_id), None)
                if existing:
                    return preview, existing
                raise Conflict("This preview was already used. Create a new preview.")
        return preview, None

    def confirm(self, preview: dict, confirmation: str):
        if confirmation != preview["confirmation"]:
            raise Denied(f"Confirmation required. Type exactly: {preview['confirmation']}")
        if preview["expires"] <= now():
            raise Conflict("This preview expired. Create a new preview.")
        if preview["owner"] != str(self.state):
            raise Conflict("This preview belongs to another account profile.")

    def commit(self, preview_id: str, confirmation: str) -> dict:
        if disabled():
            raise ValueError(DISABLED)
        preview, existing = self.claimable(preview_id, "write")
        if existing:
            return existing
        self.confirm(preview, confirmation)
        if not preview["eligible"]:
            raise VerificationFailed("Verification did not pass: " + "; ".join(preview["blockers"]))
        pid = preview["project_id"]
        with self.store.connection() as db:
            binding = self.linked_binding(db, pid)
        root = self.root(binding)
        with self.locked(root):
            with self.store.connection() as db:
                binding = self.linked_binding(db, pid)
                record = Store.read(db, "projects", pid)
                run = Store.read(db, "runs", preview["run_id"])
                if binding["id"] != preview["binding"] or self.policy(db, pid) != preview["policy"]:
                    raise Conflict("Project decisions or the link changed. Create a new preview.")
                protect(db, pid, [op["path"] for op in preview["operations"]])
            if record["version"] != preview["project_version"] or binding["digest"] != preview["manifest"]:
                raise Conflict("The project changed after the preview. Create a new preview.")
            ops, payload = self.write_plan(run, record, binding, root)
            if [(o["path"], o["after_sha"], o["before_sha"]) for o in ops] != \
                    [(o["path"], o["after_sha"], o["before_sha"]) for o in preview["operations"]]:
                raise Conflict("The proposal changed after the preview. Create a new preview.")
            with self.store.connection(write=True) as db:
                tx = {"id": new_id(), "kind": "write", "binding": binding["id"], "project_id": pid,
                      "preview": preview_id, "run_id": run["id"], "status": "prepared",
                      "seq": journal.next_seq(db, binding["id"]), "created": now(), "finished": None,
                      "before_version": record["version"], "after_version": None, "error": None,
                      "operations": [{"path": o["path"], "kind": o["kind"], "before_sha": o["before_sha"],
                                      "after_sha": o["after_sha"], "mode": o["mode"], "backup": None,
                                      "folders": [], "cleanup": [], "state": "pending"} for o in ops]}
                if not journal.claim_preview(db, preview_id):
                    raise Conflict("This preview was already used. Create a new preview.")
                journal.save_transaction(db, tx)
            self.hit("prepared")
            texts = {c["path"]: c["after"] for c in run["changes"]}
            return self.apply(tx, root, payload, lambda db, project: project["files"].update(
                {op["path"]: texts[op["path"]] for op in tx["operations"]}))

    def apply(self, tx: dict, root: Path, payload: dict, update) -> dict:
        """Back up every target, write each file, verify, then commit the snapshot in one transaction."""
        mutated = False
        try:
            need = sum(len(data or b"") for data in payload.values()) * 2 + 1_000_000
            if shutil.disk_usage(root).free < need:
                raise OSError("Not enough free disk space for a safe write. Nothing was changed.")
            for index, op in enumerate(tx["operations"]):
                if op["before_sha"] is None:
                    continue
                target = policy.resolve_target(root, op["path"], exists=True)
                data = target.read_bytes()
                if manifest.digest(data) != op["before_sha"]:
                    raise Conflict(f"{op['path']} changed on disk. Nothing was written.")
                fs.write_private(self.backups / tx["id"] / f"{index}.bak", data)
                op["backup"] = f"{tx['id']}/{index}.bak"
            self.save(tx, status="writing")
            self.hit("writing")
            for index, op in enumerate(tx["operations"]):
                op["state"] = "intent"
                self.save(tx)
                target = policy.resolve_target(root, op["path"], exists=op["before_sha"] is not None)
                if fs.current_hash(target) != op["before_sha"]:
                    raise Conflict(f"{op['path']} changed on disk during the write.")
                mutated = True
                data = payload[op["path"]]
                if data is None:
                    fs.remove(target)
                    fs.remove_empty(root, op["cleanup"])
                elif op["before_sha"] is not None:
                    fs.replace(target, data, op["mode"])
                else:
                    op["folders"] = fs.make_parents(root, target)
                    self.save(tx)
                    fs.create(target, data, op["mode"])
                op["state"] = "written"
                self.save(tx)
                self.hit(f"written:{index}")
            self.save(tx, status="verifying")
            self.hit("verifying")
            for op in tx["operations"]:
                if fs.current_hash(root.joinpath(*op["path"].split("/"))) != op["after_sha"]:
                    raise OSError(f"{op['path']} did not verify after writing.")
            with self.store.connection(write=True) as db:
                project = Store.read(db, "projects", tx["project_id"])
                binding = journal.get(db, "ws_bindings", tx["binding"])
                if project["version"] != tx["before_version"] or binding["revision"] != tx["before_version"]:
                    raise Conflict("The snapshot changed during the disk write.")
                update(db, project)
                for op in tx["operations"]:
                    data = payload[op["path"]]
                    if data is None:
                        project["files"].pop(op["path"], None)
                        binding["manifest"].pop(op["path"], None)
                    else:
                        binding["manifest"][op["path"]] = self.entry(root, op["path"], data)
                project.update(version=project["version"] + 1, updated=now())
                binding.update(digest=manifest.manifest_digest(binding["manifest"]),
                               revision=project["version"], updated=now())
                tx.update(status="committed", after_version=project["version"], finished=now())
                Store.write(db, "projects", project)
                journal.put(db, "ws_bindings", binding, project=binding["project"])
                journal.save_transaction(db, tx)
            self.hit("committed")
            return tx
        except Crash:
            raise
        except BaseException as error:
            if not mutated:
                self.save(tx, status="failed", error=str(error)[:300], finished=now())
                raise
            self.restore(tx, root)
            if tx["status"] == "restored":
                raise Conflict(f"{error} The disk change was undone and the original files were restored.") from error
            raise RecoveryRequired(f"{error} Some files need review: "
                                   + ", ".join(p["path"] for p in tx["problems"])) from error

    def restore(self, tx: dict, root: Path):
        """Compensate in reverse order. Never overwrite a value this transaction did not write."""
        self.save(tx, status="restoring")
        problems = []
        for op in reversed(tx["operations"]):
            path = op["path"]
            try:
                target = policy.resolve_target(root, path, exists=None)
                current = fs.current_hash(target)
                if current == op["before_sha"]:
                    pass
                elif current == op["after_sha"]:
                    if op["before_sha"] is None:
                        fs.remove(target)
                    else:
                        data = self.backup(op)
                        if data is None:
                            raise OSError("restore point is missing or damaged")
                        if current is None:
                            fs.make_parents(root, target)
                            fs.create(target, data, op["mode"])
                        else:
                            fs.replace(target, data, op["mode"])
                else:
                    raise OSError("changed by another program; the current content was kept")
                fs.remove_empty(root, op.get("folders", []))
                op["state"] = "restored"
            except (OSError, ValueError) as error:
                problems.append({"path": path, "reason": str(error)})
        status = "recovery_required" if problems else "restored"
        self.save(tx, status=status, problems=problems, finished=now())

    # ----- rollback ------------------------------------------------------------

    def rollback_plan(self, parent: dict) -> tuple[list, dict, dict]:
        with self.store.connection() as db:
            binding = journal.get(db, "ws_bindings", parent["binding"])
            if binding["state"] != "linked":
                raise ValueError("The folder was unlinked. Link it again before rolling back.")
            history = journal.transactions(db, binding["id"])
            record = Store.read(db, "projects", parent["project_id"])
            run = Store.read(db, "runs", parent["run_id"])
        if any(t["status"] in journal.PENDING for t in history):
            raise RecoveryRequired(interrupted(parent["project_id"]))
        if parent["kind"] != "write" or parent["status"] != "committed" or parent.get("rolled_back"):
            raise Conflict("Only a committed disk write that was not rolled back can be undone.")
        latest = next(t for t in history if t["status"] == "committed")
        if latest["id"] != parent["id"]:
            raise Conflict("Roll back the most recent disk change first.")
        if not record["version"] == binding["revision"] == parent["after_version"]:
            raise Conflict("The snapshot changed after this write. Rollback was refused; nothing changed.")
        root = self.root(binding)
        changes = {c["path"]: c for c in run["changes"]}
        ops, payload = [], {}
        for op in parent["operations"]:
            path = op["path"]
            target = policy.resolve_target(root, path, exists=None)
            if fs.current_hash(target) != op["after_sha"]:
                raise Conflict(f"{path} was edited after the write. Rollback was refused; nothing changed.")
            data = None
            if op["before_sha"] is not None:
                data = self.backup(op)
                if data is None:
                    raise RecoveryRequired(f"The restore point for {path} is missing or damaged. Nothing changed.")
            change = changes[path]
            added, removed = counts(diff_for(path, change["after"], change["before"] or ""))
            ops.append({"path": path, "kind": "restore" if data is not None else "remove",
                        "before_sha": op["after_sha"], "after_sha": op["before_sha"], "mode": op["mode"],
                        "added": added, "removed": removed, "cleanup": op["folders"],
                        "diff": diff_for(path, change["after"], change["before"] or "")})
            payload[path] = data
        return ops, payload, binding

    def rollback_preview(self, transaction_id: str) -> dict:
        with self.store.connection() as db:
            parent = journal.get(db, "ws_transactions", transaction_id)
        ops, _, binding = self.rollback_plan(parent)
        preview = {"id": new_id(), "op": "rollback", "binding": binding["id"], "project_id": parent["project_id"],
                   "owner": str(self.state), "transaction": parent["id"], "operations": ops,
                   "root": binding["root"], "folder": binding["name"], "eligible": True, "blockers": [],
                   "notes": [UNSAVED, "Files this change created are removed only if they are still unchanged. "
                                      "Folders are removed only when empty."],
                   "confirmation": f"Restore {files(len(ops))} in {binding['name']}",
                   "created": now(), "expires": later(PREVIEW_SECONDS)}
        with self.store.connection(write=True) as db:
            journal.put(db, "ws_previews", preview, binding=binding["id"])
        return preview

    def rollback(self, preview_id: str, confirmation: str) -> dict:
        preview, existing = self.claimable(preview_id, "rollback")
        if existing:
            return existing
        self.confirm(preview, confirmation)
        with self.store.connection() as db:
            parent = journal.get(db, "ws_transactions", preview["transaction"])
            binding = journal.get(db, "ws_bindings", parent["binding"])
        root = self.root(binding)
        with self.locked(root):
            with self.store.connection() as db:
                parent = journal.get(db, "ws_transactions", preview["transaction"])
            ops, payload, binding = self.rollback_plan(parent)
            if [(o["path"], o["before_sha"]) for o in ops] != [(o["path"], o["before_sha"]) for o in preview["operations"]]:
                raise Conflict("The folder changed after the preview. Create a new rollback preview.")
            with self.store.connection(write=True) as db:
                tx = {"id": new_id(), "kind": "rollback", "parent": parent["id"], "binding": binding["id"],
                      "project_id": parent["project_id"], "preview": preview_id, "run_id": parent["run_id"],
                      "status": "prepared", "seq": journal.next_seq(db, binding["id"]), "created": now(),
                      "finished": None, "before_version": binding["revision"], "after_version": None, "error": None,
                      "operations": [{"path": o["path"], "kind": o["kind"], "before_sha": o["before_sha"],
                                      "after_sha": o["after_sha"], "mode": o["mode"], "backup": None,
                                      "folders": [], "cleanup": o["cleanup"], "state": "pending"}
                                     for o in reversed(ops)]}
                if not journal.claim_preview(db, preview_id):
                    raise Conflict("This preview was already used. Create a new preview.")
                journal.save_transaction(db, tx)
            run = self.store.run(parent["run_id"])
            before = {c["path"]: c["before"] for c in run["changes"]}

            def update(db, project):
                project["files"].update({p: before[p] for p, data in payload.items() if data is not None})
                stored = journal.get(db, "ws_transactions", parent["id"])
                stored["rolled_back"] = tx["id"]
                journal.save_transaction(db, stored)

            return self.apply(tx, root, payload, update)

    # ----- recovery ------------------------------------------------------------

    def recover(self, project: str, resolve: bool = False) -> dict:
        """Undo interrupted transactions. With resolve, accept reviewed third-party content."""
        self.store.project(project)
        with self.store.connection() as db:
            binding = journal.binding_for(db, project)
            if not binding:
                raise ValueError("This project has no linked folder.")
            pending = [t for t in reversed(journal.transactions(db, binding["id"])) if t["status"] in journal.PENDING]
        if not pending:
            return {"recovered": [], "status": self.status(project)}
        root = self.root(binding)
        report = []
        with self.locked(root):
            for tx in pending:
                self.restore(tx, root)
                if tx["status"] == "recovery_required" and resolve:
                    self.save(tx, status="resolved_manually")
                report.append(self.summary(tx))
        return {"recovered": report, "status": self.status(project)}

    # ----- browser pairing -----------------------------------------------------

    def pairing_code(self) -> str:
        code = secrets.token_hex(5).upper()
        code = code[:5] + "-" + code[5:]
        record = {"id": hashlib.sha256(code.encode()).hexdigest(), "expires": later(PAIRING_SECONDS), "used": False}
        with self.store.connection(write=True) as db:
            db.execute("DELETE FROM ws_pairing WHERE json_extract(data, '$.expires') < ?", (now(),))
            journal.put(db, "ws_pairing", record)
        return code

    def redeem(self, code: str) -> bool:
        key = hashlib.sha256(code.strip().upper().encode()).hexdigest()
        with self.store.connection(write=True) as db:
            try:
                record = journal.get(db, "ws_pairing", key)
            except KeyError:
                return False
            db.execute("DELETE FROM ws_pairing WHERE id = ?", (key,))
        return not record["used"] and record["expires"] > now()
