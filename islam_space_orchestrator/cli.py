"""Typer command groups and Rich output for the shared orchestration engine."""

import json
from contextlib import contextmanager
from pathlib import Path
import socket
import os
import sys
from threading import Thread
import time
from typing import Annotated
import webbrowser

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text
import typer
import uvicorn

from .api import web_app
from . import __version__, account, plans, updates
from .admin import attach, login, logout
from .server import server
from .quality import evaluate
from .reporting import html_report
from .access import heartbeat
from .messages import PROBLEMS, explain
from .engine import Engine, WORKFLOWS
from .sources import left_out, open_source
from .store import state_directory

app = typer.Typer(help="Islam Space finds and fixes problems in your code. Type islam start to open it.", invoke_without_command=True, no_args_is_help=False, add_completion=False)
space = typer.Typer(help="All commands for projects and runs.", no_args_is_help=True)
orchestrator = typer.Typer(
    help="Open the app, or run one command on a project.",
    invoke_without_command=True,
    no_args_is_help=False,
)
app.add_typer(space, name="space")
space.add_typer(orchestrator, name="orchestrator")
attach(app, orchestrator)
app.add_typer(server, name="server")
from .workspace_cli import group as disk_group  # noqa: E402

orchestrator.add_typer(disk_group, name="workspace")


def show_version(wanted: bool):
    if wanted:
        typer.echo(f"Islam Space Orchestrator {__version__}")
        raise typer.Exit()


@app.callback()
def root(ctx: typer.Context, version: Annotated[bool, typer.Option("--version", callback=show_version, is_eager=True, help="Show the installed version.")] = False):
    if ctx.invoked_subcommand is None:
        if sys.stdin.isatty() and sys.stdout.isatty():
            open_app()
        else:
            typer.echo(ctx.get_help())


ProjectID = Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")]
RunID = Annotated[str, typer.Argument(help="Run ID or unique prefix.")]

TONE = {"completed": "bright_green", "passed": "bright_green", "failed": "bright_red",
        "needs_review": "bright_yellow", "blocked": "bright_yellow", "running": "bright_cyan",
        "queued": "bright_cyan", "skipped": "bright_black", "cancelled": "bright_red"}


@contextmanager
def dashboard(engine: Engine, port: int):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", port))
        listener.listen(128)
        address = f"http://127.0.0.1:{listener.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(web_app(engine), log_level="warning", access_log=False))
        worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        worker.start()
        deadline = time.monotonic() + 8
        while not server.started and worker.is_alive() and time.monotonic() < deadline:
            time.sleep(0.025)
        if not server.started:
            server.should_exit = True
            raise RuntimeError("The dashboard could not start.")
        stop = heartbeat()
        try:
            yield address, worker
        finally:
            stop.set()
            server.should_exit = True
            worker.join(timeout=5)


@contextmanager
def workspace(*, seed: bool = False):
    engine = Engine(state_directory(), seed=seed)
    if engine.store.warning:
        Console(stderr=True, markup=False).print(engine.store.warning)
    try:
        yield engine
    finally:
        if engine.busy():
            Console(stderr=True, markup=False).print("Stopping the analysis. This can take a moment.")
        engine.stop()


def resolve_source(engine: Engine, location: str, ref: str = "") -> dict:
    skipped = []
    name, kind, files, place = open_source(location, ref, skipped)
    project = engine.store.add_project(name, kind, files, place)
    if skipped:
        Console(stderr=True, markup=False, highlight=False).print(left_out(skipped))
    return project


def console() -> Console:
    return Console(markup=False, emoji=False)


def phase(value: str) -> Text:
    return Text(value.replace("_", " ").title(), style=TONE.get(value, ""))


def report(run: dict) -> Table:
    metrics = run["metrics"]
    table = Table(title=Text(f'{run["project_name"]}  /  {run["id"]}', style="bold bright_cyan"),
                  title_justify="left", box=None, padding=(0, 2))
    table.add_column("Status")
    table.add_column("Workflow")
    table.add_column("Findings", justify="right")
    table.add_column("Changes", justify="right")
    table.add_column("Checks", justify="right")
    table.add_row(phase(run["status"]), Text(run["plan"]["name"]) if run.get("plan") and run["plan"]["name"]!=run["workflow"] else WORKFLOWS[run["workflow"]], str(len(run["findings"])),
                  str(len(run["changes"])),
                  f'{metrics.get("passed", 0)} passed, {metrics.get("failed", 0)} failed, {metrics.get("blocked", 0)} blocked')
    return table


def live_view(out: Console, run: dict):
    """The agent mesh above the run table while a run is active, when the terminal is large enough."""
    from rich.console import Group
    from .mesh_art import render as mesh

    height = min(22, out.height - 8)
    if not out.is_terminal or out.width < 60 or height < 15:
        return report(run)
    return Group(mesh(run, min(out.width, 132), height, time.time()), report(run))


def show_report(out: Console, run: dict):
    out.print(report(run))
    if run.get("notice"):
        out.print(Text(run["notice"] + " The free local check did the work.", style="bright_yellow"))
    if run.get("nodes"):
        out.print(Text("  ·  ".join(k+" "+v for k,v in run["nodes"].items())))
    if run.get("quality"):
        gate = run["quality"]
        grade = "No grade" if gate["after"] is None else f"Grade {gate['after']}/100   {'PASS' if gate['passed'] else 'HOLD'}"
        out.print(f"{grade}   " + ", ".join(gate["reasons"]))
    if "ai_cost" in run:
        out.print(f"Hosted AI | {run['model_calls']} calls | {run['ai_tokens']} tokens | USD {run['ai_cost']:.8f}")
        for stage, note in run["ai_notes"].items():
            out.print(Text(f"{stage.title()}  {note}"))
    errors = [item for item in run["checks"]["after"] if item["status"] in {"failed", "blocked"}]
    for item in errors:
        detail = item["output"].splitlines()[-1] if item["output"].strip() else item["status"]
        out.print(Text.assemble((f'{item["name"]}: ', "bright_yellow"), detail))
    if run["status"] in {"failed", "needs_review", "cancelled"} and run["events"]:
        out.print(Text(run["events"][-1]["message"]))


def select_run(engine: Engine, identifier: str | None) -> dict:
    runs = engine.overview()["runs"]
    if not identifier:
        if not runs:
            raise ValueError("No runs yet. Start one with: islam space orchestrator run --repo FOLDER.")
        return engine.store.run(runs[0]["id"])
    try:
        return engine.store.run(identifier)
    except KeyError:
        matches = [item for item in runs if item["id"].startswith(identifier)]
        if len(matches) > 1:
            raise ValueError("That run ID prefix matches multiple runs.") from None
        if matches:
            return engine.store.run(matches[0]["id"])
        raise ValueError(f"Run {identifier!r} was not found.") from None


def open_app(web=False, no_browser=False, port=0, project_path=None, text_art=False, result=None, no_motion=False):
    if no_browser and not web:
        raise typer.BadParameter("Use --no-browser together with --web.")
    if result and project_path:
        raise typer.BadParameter("Choose either --result or --import.")
    with workspace(seed=not result) as engine:
        selected = select_run(engine, result) if result else None
        project_id = resolve_source(engine, project_path)["id"] if project_path else None
        if selected:
            project_id = selected["project_id"]
        with dashboard(engine, port) as (url, worker):
            if selected and web:
                url += "/?run=" + selected["id"]
            if web:
                typer.echo(f"Islam Space Orchestrator | {url}")
                from .workspace import Workspace, disabled
                if not disabled():
                    typer.echo("Disk pairing code (private, single use, 15 minutes): "
                               + Workspace(engine.store).pairing_code())
                if not no_browser:
                    webbrowser.open(url)
                while worker.is_alive():
                    worker.join(timeout=0.5)
            else:
                from .terminal import Terminal, terminal_image_widget

                image_widget = None if text_art else terminal_image_widget()
                terminal = Terminal(engine, url, project_id or engine.recent_project(), image_widget=image_widget, motion=not (no_motion or os.environ.get("ISLAM_NO_MOTION")))
                if selected:
                    terminal.run_id = selected["id"]
                if terminal.motion:
                    from .awakening import welcome
                    terminal.welcomed = welcome()  # Only before the first start on this computer.
                terminal.run()
                if terminal.newer:
                    # The app is closed now, so the command can be copied and used at once.
                    typer.echo(f"Version {terminal.newer['version']} is available. You have {__version__}. To update, run:\n\n"
                               f"{terminal.newer['command']}\n")


@orchestrator.callback()
def launch(
    ctx: typer.Context,
    web: Annotated[bool, typer.Option("--web", help="Open the dashboard in the browser instead of the console.")] = False,
    no_browser: Annotated[bool, typer.Option("--no-browser", help="With --web, print the dashboard address without opening a browser.")] = False,
    port: Annotated[int, typer.Option(min=0, max=65535, help="Port for the dashboard on this computer, or 0 to choose one automatically.")] = 0,
    project_path: Annotated[str | None, typer.Option("--import", help="Open this folder, file, ZIP or HTTPS Git URL at startup.")] = None,
    text_art: Annotated[bool, typer.Option("--text-art", help="Use text in place of pictures in the console.")] = False,
    result: Annotated[str | None, typer.Option("--result", help="Open a saved run by ID in the terminal or web dashboard.")] = None,
    no_motion: Annotated[bool, typer.Option("--no-motion", help="Skip the terminal intro and animations.")] = False,
):
    if ctx.invoked_subcommand is not None:
        if web or no_browser or port or project_path or text_art or no_motion or result:
            raise typer.BadParameter("--web, --no-browser, --port, --import, --text-art, --result and --no-motion only open the app. Remove them here.")
        return
    open_app(web, no_browser, port, project_path, text_art, result, no_motion)


@app.command("start")
def start(folder: Annotated[str | None, typer.Argument(help="Project to open: a folder, file, ZIP or HTTPS Git URL.")] = None,
          web: Annotated[bool, typer.Option("--web", help="Open the app in the browser instead of this window.")] = False,
          no_motion: Annotated[bool, typer.Option("--no-motion", help="Skip the terminal intro and animations.")] = False):
    """Open the app. The same as islam space orchestrator."""
    open_app(web=web, project_path=folder, no_motion=no_motion)


@app.command("intro")
def intro():
    """Play the opening scene again. Press Enter to close it."""
    from .awakening import SMALLEST, play
    try:
        shown = play(hold=None)
    except OSError:
        shown = False
    if not shown:
        typer.echo(f"This window cannot show the scene. It needs colours and at least {SMALLEST[0]} columns and {SMALLEST[1]} rows.")


@app.command("stop")
def stop():
    """Stop the dashboard that runs in the background, if there is one."""
    from .server import current, halt, lock, probe
    with lock():
        if not probe(current()):
            typer.echo("Nothing runs in the background. To close the app, press 0 in its window.")
            return
        halt()


@app.command("status")
def overall_status():
    """Show your account, whether it can use AI now, whether the dashboard runs in the background, and whether there is a newer version."""
    from .server import current, probe
    out, look = Console(highlight=False, emoji=False), account.look()
    name = look.get("name") or account.saved_name()
    if not look:
        state, tone, detail = "not signed in", "bright_yellow", "The free local check works. To use AI: islam login"
    elif look.get("error"):
        state, tone, detail = look["state"].lower(), "bright_red", look["error"]
    else:
        state, tone, detail = "active", "bright_green", f"{look['used']} of {look['quota']} AI runs today, ${look['spent']:.2f} of ${look['budget']:.2f}"
    dashboard = current()
    ai = bool(look) and account.read_choices(state_directory()).get("ai", True)
    if not look.get("error"):
        detail += "" if ai or not look else ". Only the free local check runs until you turn AI on in Settings (key 6)"
    rows = [("Version", Text(__version__)), ("Account", Text.assemble((name + "  " if name else "", "bold"), (state, f"bold {tone}"))),
            ("", Text(detail)),
            ("AI agents", Text("ON", "bold bright_green") if ai and not look.get("error") else Text("OFF", "bold bright_yellow")),
            ("Background", Text(f"http://127.0.0.1:{dashboard['port']}" if probe(dashboard) else "nothing is running")),
            ("Open the app", Text("islam start"))]
    table = Table(box=None, show_header=False, padding=(0, 2, 0, 0))
    for label, value in rows:
        table.add_row(Text(label, style="bright_black"), value)
    out.print(table)
    newer = updates.look()
    if newer:
        out.print(Text(f"\nVersion {newer['version']} is available. Close the app, then run:\n", style="bright_yellow"))
        typer.echo(newer["command"] + "\n")  # On one line, so that it can be copied.


app.command("login")(login)
app.command("logout")(logout)


@orchestrator.command("run")
def run_command(
    repo: Annotated[str | None, typer.Option("--repo", "-r", help="Local folder, source file, ZIP, or HTTPS Git URL.")] = None,
    project: Annotated[str | None, typer.Option(help="ID of an existing workspace project.")] = None,
    ref: Annotated[str, typer.Option(help="Branch or tag for an HTTPS Git URL.")] = "",
    workflow: Annotated[str | None, typer.Option(help="What to do: repair, review, security, performance, tests or architecture. Default: repair.")] = None,
    all_agents: bool = typer.Option(False,"--all",help="Run every agent. This is the full repair. AI still needs --model."),
    agents: str = typer.Option("",help="Only these agents, separated by commas: review, security, performance, architecture, repair, tests, judge."),
    pipeline: Path | None = typer.Option(None,exists=True,dir_okay=False,help="JSON plan file that sets the agents and their order."),
    dry_run: bool = typer.Option(False,"--dry-run",help="Check and print the plan without running anything."),
    goal: Annotated[str, typer.Option(help="What the agents should pay attention to, in one sentence.")] = "",
    full: Annotated[bool, typer.Option("--full", help="Also run the project's own tests in Docker.")] = False,
    model: Annotated[bool, typer.Option("--model", help="Use AI. Sends your source code to the AI service and uses your budget.")] = False,
    gate: Annotated[bool, typer.Option("--gate", help="Return exit code 2 when the result does not pass.")] = False,
    minimum: Annotated[int, typer.Option("--min-score", min=0, max=100, help="Lowest grade that passes with --gate.")] = 80,
    json_output: Annotated[bool, typer.Option("--json", help="Print the full result as JSON.")] = False,
):
    """Run an analysis from the command line."""
    if repo and project:
        raise typer.BadParameter("Choose --repo or --project.")
    if ref and (project or not repo):
        raise typer.BadParameter("--ref requires an HTTPS --repo.")
    if sum([workflow is not None,all_agents,bool(agents),pipeline is not None])>1:
        raise typer.BadParameter("Choose only one of --workflow, --all, --agents, --pipeline.")
    workflow=workflow or 'repair'
    if workflow not in WORKFLOWS:
        raise typer.BadParameter("Workflow must be one of " + ", ".join(WORKFLOWS) + ".")
    raw=json.loads(pipeline.read_text(encoding="utf-8-sig")) if pipeline else None
    if pipeline and raw is None:
        raise ValueError("This file is not a plan.")
    plan=plans.compile_plan(workflow,agents,raw,model)
    if dry_run:
        typer.echo(json.dumps(plan,indent=2))
        return
    out = console()
    with workspace() as engine:
        try:
            record = engine.store.project(project) if project else resolve_source(engine, repo or ".", ref)
        except KeyError:
            raise ValueError(f"Project {project!r} was not found.") from None
        trace = engine.start(record["id"], workflow, goal, model, full, plan=plan, background=out.is_terminal and not json_output)
        if not trace["finished"]:
            with Live(live_view(out, trace), console=out, refresh_per_second=10, transient=True) as live:
                try:
                    while not trace["finished"]:
                        time.sleep(0.1)
                        trace = engine.store.run(trace["id"])
                        live.update(live_view(out, trace))
                except KeyboardInterrupt:
                    try:
                        engine.cancel(trace["id"])
                    except ValueError:
                        pass
                    raise
        trace["quality"] = evaluate(trace, minimum)
        if out.is_terminal and not json_output and not model and account.status(engine)["ai"]:
            out.print("Free local check. Add --model to run this with your AI agents.", style="bright_yellow")
        if json_output:
            trace["schema_version"]=1
            typer.echo(json.dumps(trace, ensure_ascii=False))
        else:
            show_report(out, trace)
        if gate and not trace["quality"]["passed"]:
            raise typer.Exit(2)
        if trace["status"] != "completed":
            raise typer.Exit(1)


@orchestrator.command()
def projects():
    """List snapshots in the workspace."""
    with workspace() as engine:
        items = engine.overview()["projects"]
    if not items:
        typer.echo("No projects saved.")
        return
    table = Table("Project ID", "Project", "Source", "Files", "Revision", box=None)
    for item in items:
        table.add_row(item["id"], Text(item["name"]), item["source"], str(item["file_count"]), str(item["version"]))
    console().print(table)


@orchestrator.command()
def history(
    limit: Annotated[int, typer.Option("-n", "--limit", min=1, max=100, help="Number of runs to show.")] = 10,
):
    """List previous workflow runs."""
    with workspace() as engine:
        records = engine.overview()["runs"][:limit]
    if not records:
        typer.echo("No runs recorded.")
        return
    table = Table("Run ID", "Project", "Workflow", "Status", "Started (UTC)", box=None)
    for run in records:
        table.add_row(run["id"], Text(run["project_name"]), Text(run.get("pipeline_name") or WORKFLOWS[run["workflow"]]),
                      phase(run["status"]), run["created"][:19].replace("T", " "))
    console().print(table)


@orchestrator.command()
def status(
    run_id: Annotated[str | None, typer.Argument(help="Run ID or unique prefix. Defaults to the latest run.")] = None,
):
    """Show checks and results for a run."""
    with workspace() as engine:
        trace = select_run(engine, run_id)
    show_report(console(), trace)
    if trace["status"] != "completed":
        raise typer.Exit(1)


@orchestrator.command()
def patch(
    run_id: Annotated[str | None, typer.Argument(help="Run ID or unique prefix. Defaults to the latest run.")] = None,
    output: Annotated[Path | None, typer.Option("--output", "-o", help="Write the diff to a new file.")] = None,
):
    """Export the proposed unified diff."""
    with workspace() as engine:
        trace = select_run(engine, run_id)
    diff = "".join(change["diff"] for change in trace["changes"])
    if not diff:
        raise ValueError("This run has no proposed changes.")
    if output is None:
        typer.echo(diff, nl=False)
    else:
        with output.open("x", encoding="utf-8", newline="\n") as file:
            file.write(diff)
        typer.echo(str(output))


@orchestrator.command("report")
def export_report(run_id: str | None = typer.Option(None, help="Run ID or unique prefix. Defaults to the latest run."),
                  html: bool = typer.Option(True,"--html",help="HTML is the only format, so this option is not needed."),
                  output: Path | None = typer.Option(None,"--output","-o",help="New file to write. Defaults to report-RUN_ID.html.")):
    """Write a standalone HTML report, including the proposed source diff."""
    with workspace() as engine:
        run = select_run(engine, run_id)
    path = output or Path(f"report-{run['id']}.html")
    with path.open("x",encoding="utf8") as file:
        file.write(html_report(run))
    typer.echo(str(path.resolve()))


@orchestrator.command("gate")
def gate_result(run_id: str | None = typer.Option(None, help="Run ID or unique prefix. Defaults to the latest run."),
                minimum: int = typer.Option(80,"--min-score",min=0,max=100,help="Lowest grade that passes.")):
    """Show whether a saved run passes. Exit code 2 means HOLD."""
    with workspace() as engine:
        run = select_run(engine,run_id)
    gate = evaluate(run,minimum)
    typer.echo(f"{'PASS' if gate['passed'] else 'HOLD'}   Grade {gate['after']} / 100   Lowest grade that passes: {minimum}")
    for issue in gate["reasons"]:
        typer.echo("- "+issue)
    if not gate["passed"]:
        raise typer.Exit(2)


@orchestrator.command("graph")
def graph_view(project: ProjectID,
               focus: str = typer.Option("", help="File or symbol to put in the middle."),
               query: str = typer.Option("", help="Search files, symbols and languages."),
               depth: int = typer.Option(2, help="How many links to follow from the focus."),
               offset: int = typer.Option(0, help="Skip this many results, to read the next page."),
               graphify: Path | None = typer.Option(None, help="Graphify JSON file to combine with the map.")):
    """Inspect symbols and reverse impact. Optional offline Graphify JSON."""
    from .knowledge import explore,graph
    with workspace() as engine:
        external=json.loads(graphify.read_text(encoding="utf8")) if graphify else None
        data=graph(engine.store,engine.store.project(project),external)
        typer.echo(json.dumps(explore(data,focus,query,depth,offset),ensure_ascii=False,indent=2))

@orchestrator.command()
def memory(project: ProjectID,
           action: str = typer.Option("list", help="list, add, edit, pin, or forget."),
           text: str = typer.Option("", help="The rule or note, up to 400 characters. For protect: a file or folder path."),
           key: str = typer.Option("", help="ID of an existing entry, for edit, pin and forget."),
           kind: str = typer.Option("rule", help="rule, protect, note, or suggestion."),
           expires: str = typer.Option("", help="Optional last day, for example 2030-12-31. The rule ends at midnight (UTC).")):
    """Project rules: list, add, edit, pin, forget. Kinds: rule, protect, note, suggestion."""
    from .decisions import remember
    with workspace() as engine:
        typer.echo(json.dumps(remember(engine.store,project,action,text,key,kind,expires),ensure_ascii=False,indent=2))

@orchestrator.command()
def plan(project: ProjectID, goal: str = typer.Argument(..., help="What you want to achieve, in one sentence."),
         model: bool = typer.Option(False,"--model",help="Prepare the plan for a run with hosted AI."),
         output: Path | None = typer.Option(None, help="New file for the plan, to edit and reuse with run --pipeline.")):
    """Plan only. Optionally write an editable pipeline JSON."""
    from .decisions import propose
    with workspace() as engine:
        result=propose(engine.store,project,goal,model)
        if output:
            with output.open('x',encoding='utf8') as fp:
                json.dump(result['plan'],fp,indent=2)
        typer.echo(json.dumps(result,ensure_ascii=False,indent=2))

@orchestrator.command("editor")
def editor_input():
    """Local JSON v1 bridge for an editor. Read one snapshot from standard input."""
    from .sources import checked_files
    payload=json.loads(sys.stdin.buffer.read(9000000).decode('utf8'))
    if payload.get('version')!=1 or payload.get('workflow') not in ('review','tests','repair'):
        raise ValueError('The VS Code extension and the app do not fit together. Update both.')
    files=checked_files(payload['files'])
    with workspace() as engine:
        project=engine.store.add_project("Editor","editor",files,"VS Code")
        run=engine.start(project["id"],payload["workflow"],"",False,False,background=False)
        typer.echo(json.dumps(dict(version=1,run=run)))

@orchestrator.command()
def mission(project: ProjectID,
            action: str = typer.Option("list", help="create, list, edit, approve, reject, resume, discard, or replan."),
            key: str = typer.Option("", help="Mission ID. Needed for every action except create and list."),
            goal: str = typer.Option("", help="What to build or check, up to 1,200 characters."),
            recipe: str = typer.Option("analysis", help="analysis, autonomous, notifications, or inventory."),
            model: bool = typer.Option(False,"--model",help="Use hosted AI. Required by autonomous, which pays for planning on create."),
            full: bool = typer.Option(False,"--full",help="Run the project's tests in Docker."),
            pause: bool = typer.Option(False,"--pause",help="Stop before verification, so you can look first. Local missions only."),
            pipeline: Path | None = typer.Option(None, help="JSON plan that replaces the proposed one, for edit."),
            seconds: int | None = typer.Option(None, help="Active time limit in seconds. No limit by default."),
            calls: int | None = typer.Option(None, help="Highest number of AI requests. No limit by default.")):
    """Create, list, edit, approve, reject, resume, discard or replan. --recipe autonomous --model uses paid planning batches on create. Use --key for mission ID."""
    from .missions import transact
    with workspace() as engine:
        item=transact(engine,project,action,key,goal,model,full,recipe,json.loads(pipeline.read_text(encoding='utf-8-sig')) if pipeline else None,pause,seconds,calls)
        if action=="approve":
            engine.executor.shutdown(wait=True)
            if item.get('pause') and engine.store.run(item['run_id'])['status']=='paused':
                item['status']='paused'
            else:
                item=transact(engine,project,'resume',key)
        typer.echo(json.dumps(item,ensure_ascii=False,indent=2))

@orchestrator.command()
def create(goal: str = typer.Argument(..., help="The change you want, in one sentence."),
           folder: str = typer.Option(..., "--folder", help="Existing local project folder to link and write to."),
           model: bool = typer.Option(False, "--model", help="Use AI. Sends your source code to the AI service and uses your budget."),
           calls: int | None = typer.Option(None, min=5, help="Highest number of AI requests. The lowest value is 5."),
           seconds: int | None = typer.Option(None, min=1, help="Optional active time limit in seconds.")):
    """Describe a change. Plan, approve, verify, then confirm the disk write. Three separate decisions."""
    from .workspace_cli import create_flow
    create_flow(goal, folder, model, calls, seconds)

@orchestrator.command("apply")
def apply_run(run_id: RunID):
    """Apply the complete verified diff to the local snapshot only."""
    with workspace() as engine:
        typer.echo(json.dumps(engine.store.apply(run_id)['application']))

@orchestrator.command("rollback")
def rollback_run(run_id: RunID):
    """Revert the most recent applied snapshot revision."""
    with workspace() as engine:
        typer.echo(json.dumps(engine.store.rollback(run_id)['application']))

def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        # Windows gives a file or a pipe an old alphabet, in which many names cannot be written.
        if hasattr(stream, "reconfigure") and not stream.isatty() and not os.environ.get("PYTHONIOENCODING"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        app(args=argv, prog_name="islam")
        return 0
    except SystemExit as error:
        return int(error.code or 0)
    except KeyboardInterrupt:
        return 130
    except PROBLEMS as error:
        Console(stderr=True, markup=False, emoji=False).print(f"Islam Space Orchestrator: {explain(error)}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))


