"""A per-workspace loopback service. Never send signals to an unverified PID."""
from contextlib import contextmanager
import json
import os
import socket
import subprocess
import sys
import time
import uuid
from http.client import HTTPConnection

from filelock import FileLock, Timeout
from starlette.requests import Request
from starlette.responses import Response
import typer
import uvicorn

from .api import web_app
from .engine import Engine
from .access import heartbeat
from .store import state_directory,base_directory

server = typer.Typer(help="The dashboard that runs in the background.", no_args_is_help=True)


def directory():
    """One dashboard serves this computer, whichever account is signed in."""
    root = base_directory()
    root.mkdir(parents=True, exist_ok=True)
    return root


def saved(folder):
    try:
        cfg = json.loads((folder / "server.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return cfg if isinstance(cfg, dict) and type(cfg.get("port")) is int and isinstance(cfg.get("instance"), str) else {}


def current():
    # Until 0.7.3 every account had its own file. A dashboard of that version can still be running after an update.
    found = [cfg for folder in dict.fromkeys((directory(), state_directory())) if (cfg := saved(folder))]
    return next(filter(probe, found), found[0] if found else {})


def probe(cfg, stop=False):
    if not cfg:
        return False
    conn = HTTPConnection("127.0.0.1", cfg["port"], timeout=2)
    try:
        conn.request("POST" if stop else "GET", "/_service", headers={"X-Instance": cfg["instance"]})
        return conn.getresponse().status == 204
    except OSError:
        return False
    finally:
        conn.close()


def serve(port, instance):
    engine = Engine(state_directory(), seed=False)
    app = web_app(engine)
    worker = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False))

    @app.api_route("/_service", methods=["GET", "POST"])
    def service(request: Request):
        if request.headers.get("X-Instance") != instance:
            return Response(status_code=403)
        if request.method == "POST":
            worker.should_exit = True
        return Response(status_code=204)

    beat = heartbeat()
    try:
        worker.run()
    finally:
        beat.set()
        engine.stop()


def launch(port):
    cfg = current()
    if probe(cfg):
        typer.echo(f"Already running on http://127.0.0.1:{cfg['port']}")
        return
    with socket.socket() as taken:
        taken.settimeout(1)
        if not taken.connect_ex(("127.0.0.1", port)):
            raise ValueError(f"Another program already uses port {port}. Choose another one with --port.")
    root = directory()
    cfg = {"port":port,"instance":uuid.uuid4().hex}
    options = {"start_new_session":True}
    if os.name == "nt":
        options = {"creationflags":subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    with (root / "server.log").open("ab") as log:
        proc = subprocess.Popen([sys.executable,*(["-I"] if sys.flags.isolated else []),"-m","islam_space_orchestrator.server"],
                                cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                env={**os.environ, "ISO_SERVICE":json.dumps(cfg),
                                     "ISLAM_ORCHESTRATOR_HOME":str(base_directory().resolve())}, **options)
    for _ in range(100):
        if proc.poll() is not None:
            break
        if probe(cfg):
            tmp = root / ("server-" + uuid.uuid4().hex)
            with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as out:
                json.dump(cfg, out)
            tmp.replace(root / "server.json")
            typer.echo(f"Running on http://127.0.0.1:{port}")
            return
        time.sleep(.12)
    if proc.poll() is None:
        proc.terminate()
    raise ValueError("The dashboard could not start. See why with: islam server logs")


def halt():
    cfg = current()
    if not probe(cfg):
        typer.echo("Stopped")
        return
    if not probe(cfg, True):
        raise ValueError("Stop request failed.")
    for _ in range(60):
        time.sleep(.1)
        if not probe(cfg):
            typer.echo("Stopped")
            return
    raise ValueError("Service is still shutting down.")


@contextmanager
def lock():
    try:
        with FileLock(str(directory() / "server.lock"), timeout=20):
            yield
    except Timeout:
        raise ValueError("Another window is starting or stopping the dashboard. Try again in a moment.") from None


@server.command()
def start(port: int = typer.Option(9000, min=1024, max=65535, help="Port on this computer.")):
    """Start the dashboard in the background."""
    with lock():
        launch(port)


@server.command()
def stop():
    """Stop the background dashboard."""
    with lock():
        halt()


@server.command()
def restart():
    """Stop, then start again on the same port."""
    with lock():
        port = current().get("port", 9000)
        halt()
        launch(port)


@server.command()
def status():
    """Show whether the dashboard is running, and its address."""
    cfg = current()
    typer.echo(f"Running on http://127.0.0.1:{cfg['port']}" if probe(cfg) else "Stopped")


@server.command()
def logs(lines: int = typer.Option(30, min=1, max=500, help="Number of lines to show.")):
    """Show the latest messages of the background dashboard."""
    path = directory() / "server.log"
    if not path.exists():
        typer.echo("No service log yet.")
        return
    with path.open("rb") as file:
        file.seek(max(0, path.stat().st_size - 100000))
        typer.echo("\n".join(file.read().decode("utf8", "replace").splitlines()[-lines:]))


if __name__ == "__main__":
    serve(**json.loads(os.environ["ISO_SERVICE"]))

