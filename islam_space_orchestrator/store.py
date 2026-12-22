"""SQLite storage shared by the terminal and dashboard."""

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import uuid


class Conflict(ValueError):
    """The workspace changed while a proposal was open."""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def base_directory() -> Path:
    override = os.environ.get("ISLAM_ORCHESTRATOR_HOME")
    if override:
        return Path(override).expanduser()
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_STATE_HOME")
    return (Path(base) if base else Path.home() / ".local" / "state") / "IslamSpaceOrchestrator"


def state_directory():
    root=base_directory()
    pointer=root/'.active-profile'
    if pointer.exists():
        import re
        name=pointer.read_text().strip()
        if not re.fullmatch('[a-z][a-z0-9_-]{1,30}',name):
            raise ValueError('Invalid workspace identity.')
        return root/'profiles'/name
    return root

class Store:
    def __init__(self, root: Path):
        self.open(root)

    def open(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.database = root / "workspace.sqlite3"
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS parsed(project TEXT,k TEXT,v TEXT,PRIMARY KEY(project,k));
                CREATE TABLE IF NOT EXISTS journal(project TEXT,kind TEXT,id TEXT,data TEXT,PRIMARY KEY(project,kind,id));
                CREATE TABLE IF NOT EXISTS projects (id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            """)

    @contextmanager
    def connection(self, write: bool = False):
        db = sqlite3.connect(self.database, timeout=15)
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()

    @staticmethod
    def read(db, table: str, identifier: str) -> dict:
        row = db.execute(f"SELECT data FROM {table} WHERE id = ?", (identifier,)).fetchone()
        if row is None:
            raise KeyError(identifier)
        data = json.loads(row[0])
        if table == "runs" and data.get("model", "local") != "local":
            data["model"] = "hosted"
        return data

    @staticmethod
    def write(db, table: str, record: dict):
        db.execute(f"INSERT OR REPLACE INTO {table} (id, data) VALUES (?, ?)",
                   (record["id"], json.dumps(record, ensure_ascii=False)))

    def project(self, identifier: str) -> dict:
        with self.connection() as db:
            return self.read(db, "projects", identifier)

    def add_project(self, name: str, source: str, files: dict, label: str = "", identifier: str | None = None) -> dict:
        record = {"id": identifier or new_id(), "name": name, "source": source, "label": label,
                  "updated": now(), "version": 1, "files": files}
        with self.connection(write=True) as db:
            if identifier:
                existing = db.execute("SELECT 1 FROM projects WHERE id = ?", (identifier,)).fetchone()
                if existing:
                    return self.read(db, "projects", identifier)
            self.write(db, "projects", record)
        return record

    def edit_project(self, identifier: str, version: int, files: dict) -> dict:
        with self.connection(write=True) as db:
            record = self.read(db, "projects", identifier)
            if record["version"] != version:
                raise Conflict("The workspace has changed. Reopen it before saving your edits.")
            from .decisions import protect
            protect(db,identifier,[p for p in files.keys()|record["files"].keys() if files.get(p)!=record["files"].get(p)])
            record.update(files=files, updated=now(), version=version + 1)
            self.write(db, "projects", record)
        return record

    def save_run(self, record: dict):
        with self.connection(write=True) as db:
            self.write(db, "runs", record)

    def run(self, identifier: str) -> dict:
        with self.connection() as db:
            return self.read(db, "runs", identifier)

    def overview(self) -> dict:
        with self.connection() as db:
            projects = [json.loads(row[0]) for row in db.execute("SELECT data FROM projects")]
            runs = [json.loads(row[0]) for row in db.execute("SELECT data FROM runs")]
        for item in projects:
            files = item.pop("files")
            item["file_count"] = len(files)
        for run in runs:
            if run.get("model", "local") != "local":
                run["model"] = "hosted"
            for key in ("events", "findings", "changes", "checks", "map", "snapshots", "ai_notes", "candidate"):
                run.pop(key, None)
        return {"projects": sorted(projects, key=lambda item: item["updated"], reverse=True),
                "runs": sorted(runs, key=lambda item: item["created"], reverse=True)[:100]}

    def apply(self, identifier: str, selected: list[str] | None = None) -> dict:
        with self.connection(write=True) as db:
            run = self.read(db, "runs", identifier)
            project = self.read(db, "projects", run["project_id"])
            if run["status"] != "completed" or run.get("application", {}).get("active"):
                raise Conflict("This run cannot be applied in its current state.")
            if project["version"] != run["base_version"]:
                raise Conflict("Run the review again on the current workspace revision.")
            changes = run["changes"]
            if selected is not None:
                if not selected or not set(selected) <= {change["path"] for change in changes}:
                    raise ValueError("Select one or more changes from this run.")
                changes = [change for change in changes if change["path"] in selected]
                if len(changes) != len(run["changes"]):
                    raise Conflict("Run a new verification for the selected subset before applying it.")
            if not changes:
                raise ValueError("This run contains no changes.")
            from .decisions import protect
            protect(db,project["id"],[c["path"] for c in changes])
            for change in changes:
                project["files"][change["path"]] = change["after"]
            project["version"] += 1
            project["updated"] = now()
            run["application"] = {"active": True, "version": project["version"],
                                  "paths": [change["path"] for change in changes], "at": now()}
            self.write(db, "projects", project)
            self.write(db, "runs", run)
        return run

    def rollback(self, identifier: str) -> dict:
        with self.connection(write=True) as db:
            run = self.read(db, "runs", identifier)
            project = self.read(db, "projects", run["project_id"])
            application = run.get("application", {})
            if not application.get("active") or project["version"] != application["version"]:
                raise Conflict("Rollback requires this change to be the latest workspace revision.")
            from .decisions import protect
            protect(db,project["id"],application["paths"])
            for change in run["changes"]:
                path = change["path"]
                if path not in application["paths"]:
                    continue
                if change["before"] is None:
                    del project["files"][path]
                else:
                    project["files"][path] = change["before"]
            project["version"] += 1
            project["updated"] = now()
            application.update(active=False, rolled_back_at=now())
            run["base_version"] = project["version"]
            self.write(db, "projects", project)
            self.write(db, "runs", run)
        return run

