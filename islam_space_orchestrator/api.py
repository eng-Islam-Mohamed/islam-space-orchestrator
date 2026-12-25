"""Loopback-only API and dashboard assets."""

import base64
from pathlib import Path
import sqlite3

from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import FileResponse, PlainTextResponse
from starlette.staticfiles import StaticFiles

from .checked import Field, Model
from .engine import Engine
from .local_api import JSONResponse, LocalApp
from .messages import explain
from .reporting import html_report
from .sources import archive_files, checked_files, left_out, open_source, read_text, repository_files
from .store import Conflict

ASSETS = Path(__file__).with_name("web")
CSP = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"


class ProjectInput(Model):
    source: str = Field(max_length=20)
    name: str = Field("", max_length=80)
    location: str = Field("", max_length=1024)
    branch: str = Field("", max_length=100)
    archive: str = Field("", max_length=10_667_000)
    files: dict[str, str] = {}
    encoded: dict[str, str] = {}  # Files that are not UTF-8, as base64.


class ProjectEdit(Model):
    version: int = Field(ge=1)
    files: dict[str, str]


class MissionInput(Model):
    seconds:int|None=None
    calls:int | None=None
    op:str="list"
    key:str=""
    goal:str=""
    model:bool=False
    tests:bool=False
    recipe:str="analysis"
    pause:bool=False
    plan:dict|None=None

class MemoryInput(Model):
    op:str="list"
    text:str=""
    key:str=""
    kind:str="rule"
    expires:str=""

class Goal(Model):
    goal:str
    model:bool=False

class SignInInput(Model):
    token: str = Field(max_length=200)
    project_id: str | None = Field(None, max_length=24)


class ChoiceInput(Model):
    ai: bool | None = None
    docker: bool | None = None
    notice: bool | None = None
    updates: bool | None = None


class RunInput(Model):
    project_id: str = Field(max_length=24)
    workflow: str = Field("repair", max_length=40)
    goal: str = Field("", max_length=1800)
    model: bool = False
    tests: bool = False
    plan: dict | None = None
    agents: str = ""
    version: int | None = None


def web_app(engine: Engine, *, container=False) -> LocalApp:
    app = LocalApp()

    @app.middleware("http")
    async def loopback(request: Request, call_next):
        host = request.url.hostname
        if host not in {"127.0.0.1", "localhost", "::1", "testserver"}:
            return JSONResponse({"detail": "Open the dashboard on localhost."}, 403)
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("origin")
            if origin and origin != f"http://{request.headers.get('host')}":
                return JSONResponse({"detail": "Open the dashboard directly to change the workspace."}, 403)
            if request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}:
                return JSONResponse({"detail": "Workspace changes require the dashboard origin."}, 403)
            length = request.headers.get("content-length")
            if length and int(length) > 12_000_000:
                return JSONResponse({"detail": "This import is too large."}, 413)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(KeyError)
    async def missing(request: Request, error: KeyError):
        return JSONResponse({"detail": "The requested workspace item was not found."}, 404)

    @app.exception_handler(ValueError)
    async def invalid(request: Request, error: ValueError):
        return JSONResponse({"detail": explain(error)}, 409 if isinstance(error, Conflict) else 400)

    @app.exception_handler(sqlite3.Error)
    async def saved_data(request: Request, error: sqlite3.Error):
        return JSONResponse({"detail": explain(error)}, 503)

    @app.exception_handler(RuntimeError)
    async def not_possible(request: Request, error: RuntimeError):
        return JSONResponse({"detail": explain(error)}, 500)

    @app.exception_handler(OSError)
    async def local_error(request: Request, error: OSError):
        return JSONResponse({"detail": explain(error)}, 400)

    @app.get("/")
    def home():
        return FileResponse(ASSETS / "index.html")

    from .knowledge import graph,explore
    from .decisions import propose,remember
    from .store import state_directory

    @app.middleware("http")
    async def profile(request:Request,call_next):
        if request.url.path.startswith("/api/") and not engine.switching and engine.local_root and engine.local_root!=state_directory():
            await run_in_threadpool(engine.follow)
            if engine.local_root==state_directory():
                return JSONResponse({"detail":"The account was changed in another window. This page now shows the new one.","reload":True},409)
            if request.method!="GET":
                return JSONResponse({"detail":"The account was changed in another window. Wait for the current analysis to finish."},409)
        return await call_next(request)

    @app.get("/api/projects/{pid}/graph")
    def graph_info(pid:str,focus:str="",query:str="",depth:int=2,offset:int=0):
        return explore(graph(engine.store,engine.store.project(pid)),focus,query,depth,offset)

    @app.post("/api/projects/{pid}/memory")
    def memory(pid:str,data:MemoryInput):
        return remember(engine.store,pid,**data.dump())

    @app.post("/api/projects/{pid}/plan")
    def planner(pid:str,data:Goal):
        return propose(engine.store,pid,data.goal,data.model)

    @app.post("/api/projects/{pid}/missions")
    def missions(pid:str,data:MissionInput):
        from .missions import transact
        if container and (data.model or data.tests or data.op=="approve"):
            raise ValueError("Run missions from the desktop installation.")
        return transact(engine,pid,**data.dump())

    @app.post("/api/validate")
    def validate_plan(data:dict):
        from .plans import validate
        return validate(data,data.get('mode')=='hosted')

    @app.get("/api/overview")
    def overview():
        return engine.overview()

    from . import account, updates

    @app.get("/api/session")
    def session():
        if container:
            return {"signed_in": False, "ai": False, "ai_choice": False, "docker_choice": False,
                    "notice": False, "updates": False, "name": "", "container": True}
        return {**account.status(engine), "container": False}

    @app.get("/api/session/usage")
    def session_usage():
        return {} if container else account.usage(engine)

    @app.get("/api/session/update")
    def session_update():
        return {} if container else account.news(engine)

    @app.post("/api/session/sign-in")
    def sign_in(data: SignInInput):
        if container:
            raise ValueError("Sign in from the desktop installation.")
        result = account.sign_in(engine, data.token, data.project_id)
        return {**account.status(engine), "container": False, "project_id": result["project_id"]}

    @app.post("/api/session/sign-out")
    def sign_out():
        if container:
            raise ValueError("Sign out from the desktop installation.")
        left = account.sign_out(engine)
        return {**account.status(engine), "container": False, "left": left}

    @app.post("/api/session/choices")
    def choices(data: ChoiceInput):
        given = data.dump(given_only=True)
        if "updates" in given:
            updates.choose(given.pop("updates") is not False)
        if given:
            account.remember(engine, **given)
        return {**account.status(engine), "container": container}

    @app.get("/api/projects/{identifier}/tests")
    def project_tests(identifier: str):
        from .runners import tests_ready
        if container:
            return {"ready": False, "detail": "Docker tests require the desktop installation."}
        ready, detail = tests_ready(engine.store.project(identifier)["files"], identifier)
        return {"ready": ready, "detail": detail}

    @app.post("/api/projects", status_code=201)
    def import_project(data: ProjectInput):
        kind, label, skipped = data.source, "", []
        if container and kind == "local": raise ValueError("Use Files or ZIP for the container dashboard.")
        if kind == "local":
            title, kind, files, label = open_source(data.location, skipped=skipped)
        elif kind == "repository":
            title, files = repository_files(data.location, data.branch, skipped)
            label = data.location
        elif kind == "archive":
            title, files = Path(data.location).stem or "Archive", archive_files(data.archive, skipped)
            label = Path(data.location).name
        elif kind in {"editor", "upload"}:
            title, files = "Code workspace", dict(data.files)
            for name, encoded in data.encoded.items():
                files[name] = read_text(base64.b64decode(encoded))
            files = checked_files(files)
        else:
            raise ValueError("Choose a supported input type.")
        return {**engine.store.add_project(data.name.strip() or title, kind, files, label), "note": left_out(skipped)}

    @app.get("/api/projects/{identifier}")
    def project(identifier: str):
        return engine.store.project(identifier)

    @app.put("/api/projects/{identifier}")
    def edit(identifier: str, data: ProjectEdit):
        return engine.store.edit_project(identifier, data.version, checked_files(data.files))

    @app.post("/api/runs", status_code=202)
    def run(data: RunInput):
        if container and (data.model or data.tests): raise ValueError("Hosted access and Docker tests require the desktop installation.")
        from .plans import compile_plan
        if data.plan is not None and data.agents:
            raise ValueError("Select one plan.")
        plan=compile_plan(data.workflow,data.agents,data.plan,data.model)
        return engine.start(data.project_id, data.workflow, data.goal, data.model, data.tests,plan=plan,version=data.version)

    @app.get("/api/runs/{identifier}")
    def run_details(identifier: str):
        from .quality import attention, doubt, explain, outcomes, partial, savable, unfixed, unread, unsavable, untried
        run = engine.store.run(identifier)
        return {**run, "unfixed": unfixed(run), "doubt": doubt(run), "untried": ". ".join(filter(None, (partial(run), untried(run)))), "outcomes": outcomes(run), "unsavable": "" if savable(run) else unsavable(run), "unread": unread(run) if run["finished"] else "", **({"explained": explain(run)} if attention(run) else {})}

    @app.post("/api/runs/{identifier}/cancel")
    def cancel(identifier: str):
        return engine.cancel(identifier)

    @app.post("/api/runs/{identifier}/apply")
    def apply(identifier: str):
        return engine.store.apply(identifier)

    @app.post("/api/runs/{identifier}/rollback")
    def rollback(identifier: str):
        return engine.store.rollback(identifier)

    @app.get("/api/runs/{identifier}/report")
    def report(identifier: str):
        record = engine.store.run(identifier)
        return PlainTextResponse(html_report(record), media_type="text/html", headers={
            "Content-Disposition": f'attachment; filename="report-{record["id"]}.html"'})

    @app.get("/api/runs/{identifier}/changes")
    def download(identifier: str):
        record = engine.store.run(identifier)
        return PlainTextResponse("".join(change["diff"] for change in record["changes"]),
                                 headers={"Content-Disposition": f'attachment; filename="islam-{record["id"]}.patch"'})

    attach_disk(app, engine, container)
    app.mount("/assets", StaticFiles(directory=ASSETS), name="assets")
    return app


class SessionRequired(Exception):
    """A disk route was called without a paired, unexpired local session."""


def attach_disk(app: LocalApp, engine: Engine, container: bool):
    """Separate namespace. Hosted tokens and local imports grant no disk permission."""
    import secrets
    import time
    from .workspace import Workspace
    from .workspace.models import CommitInput, LinkInput, PairInput, PreviewInput, RefreshInput, RollbackPreviewInput

    disk = Workspace(engine.store)
    sessions: dict[str, tuple[float, Path]] = {}  # Each session belongs to the workspace it was paired in.
    failures = {"count": 0, "until": 0.0}

    @app.exception_handler(SessionRequired)
    async def unpaired(request: Request, error: SessionRequired):
        return JSONResponse({"detail": str(error), "code": "disk_session_required"}, 403)

    def guard(request: Request):
        if container:
            raise SessionRequired("Disk actions are unavailable in the container dashboard.")
        host = request.headers.get("host", "")
        if request.headers.get("origin") != f"http://{host}":
            raise SessionRequired("Disk actions require the dashboard origin.")
        if not request.headers.get("content-type", "").startswith("application/json"):
            raise SessionRequired("Disk actions accept JSON only.")
        token = request.headers.get("x-disk-session", "")
        now = time.monotonic()
        for key, (expiry, root) in list(sessions.items()):
            if expiry <= now or root != disk.state:
                sessions.pop(key)
        if not token or not any(secrets.compare_digest(token, key) for key in sessions):
            raise SessionRequired("Pair this dashboard for disk actions. Run: islam space orchestrator workspace pair")

    @app.get("/api/workspace/projects/{pid}")
    def disk_status(pid: str):
        if container:
            return {"project_id": pid, "state": "snapshot_only", "label": "Copy only", "eligible": False,
                    "detail": "Disk actions are unavailable in the container dashboard."}
        return disk.status(pid)

    @app.get("/api/workspace/projects/{pid}/history")
    def disk_history(pid: str):
        return [] if container else disk.history(pid)

    @app.post("/api/workspace/session")
    def pair(data: PairInput, request: Request):
        if container:
            raise SessionRequired("Disk actions are unavailable in the container dashboard.")
        if request.headers.get("origin") != f"http://{request.headers.get('host', '')}":
            raise SessionRequired("Pairing requires the dashboard origin.")
        if time.monotonic() < failures["until"]:
            raise SessionRequired("Too many attempts. Wait five minutes and request a new code.")
        if not disk.redeem(data.code):
            failures["count"] += 1
            if failures["count"] >= 5:
                failures.update(count=0, until=time.monotonic() + 300)
            raise SessionRequired("That pairing code is invalid, used or expired.")
        failures["count"] = 0
        token = secrets.token_urlsafe(32)
        sessions[token] = (time.monotonic() + 900, disk.state)
        return {"token": token, "expires_in": 900}

    @app.post("/api/workspace/session/end")
    def unpair(request: Request):
        guard(request)
        sessions.pop(request.headers.get("x-disk-session", ""), None)
        return {"ok": True}

    @app.post("/api/workspace/previews")
    def disk_preview(data: PreviewInput, request: Request):
        guard(request)
        return disk.preview(data.run_id)

    @app.post("/api/workspace/commits")
    def disk_commit(data: CommitInput, request: Request):
        guard(request)
        return disk.commit(data.preview_id, data.confirm)

    @app.post("/api/workspace/rollback-previews")
    def disk_rollback_preview(data: RollbackPreviewInput, request: Request):
        guard(request)
        return disk.rollback_preview(data.transaction_id)

    @app.post("/api/workspace/rollbacks")
    def disk_rollback(data: CommitInput, request: Request):
        guard(request)
        return disk.rollback(data.preview_id, data.confirm)

    @app.post("/api/workspace/projects/{pid}/refresh")
    def disk_refresh(pid: str, data: RefreshInput, request: Request):
        guard(request)
        return disk.refresh(pid, data.replace_snapshot)

    @app.post("/api/workspace/projects/{pid}/recover")
    def disk_recover(pid: str, request: Request):
        guard(request)
        return disk.recover(pid)

    # The local server reads the folder itself. A paired session is required, and linking only reads.
    @app.post("/api/workspace/inspections")
    def disk_inspect(data: LinkInput, request: Request):
        guard(request)
        return disk.inspect(data.path)

    @app.post("/api/workspace/links")
    def disk_link(data: LinkInput, request: Request):
        guard(request)
        return disk.link(data.path)


