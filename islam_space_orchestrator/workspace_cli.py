"""CLI for linked folders. Every disk write needs an interactive, typed confirmation."""

from functools import wraps
import json
from pathlib import Path
import sys
from typing import Annotated

from rich.console import Console
from rich.table import Table
from rich.text import Text
import typer

from . import environments
from .messages import PROBLEMS, explain
from .store import Conflict
from .workspace import Workspace
from .workspace.service import Denied, RecoveryRequired, VerificationFailed

EXIT_INVALID, EXIT_CONFLICT, EXIT_VERIFICATION, EXIT_DENIED, EXIT_RECOVERY = 3, 4, 5, 6, 7
EXIT_CODES = """Exit codes: 0 success, 3 invalid input, 4 conflict, 5 failed verification,
6 approval denied or cancelled, 7 recovery required."""

group = typer.Typer(help="Link a local folder and write verified changes to it. " + EXIT_CODES,
                    no_args_is_help=True)


def out() -> Console:
    return Console(markup=False, emoji=False, highlight=False)


def interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def guarded(command):
    """Map service errors to documented exit codes."""
    @wraps(command)
    def run(*args, **kwargs):
        try:
            return command(*args, **kwargs)
        except RecoveryRequired as error:
            code, message = EXIT_RECOVERY, str(error)
        except Conflict as error:
            code, message = EXIT_CONFLICT, str(error)
        except VerificationFailed as error:
            code, message = EXIT_VERIFICATION, str(error)
        except Denied as error:
            code, message = EXIT_DENIED, str(error)
        except typer.Abort:  # The input ended, or Ctrl+C at a question.
            code, message = EXIT_DENIED, "Cancelled. Nothing was changed."
        except PROBLEMS as error:
            code, message = EXIT_INVALID, explain(error)
        Console(stderr=True, markup=False, emoji=False).print(f"Islam Space Orchestrator: {message}")
        raise typer.Exit(code)
    return run


def require_terminal():
    if not interactive():
        raise Denied("Disk writes need an interactive terminal. Run this command yourself and confirm it.")


def typed(phrase: str):
    """Default is cancel. Only the exact phrase approves the write."""
    answer = typer.prompt(f'Type "{phrase}" to continue, or press Enter to cancel', default="",
                          show_default=False)
    if answer.strip() != phrase:
        raise Denied("Cancelled. Nothing was written.")


def engine():
    from .cli import workspace

    return workspace()


def show_status(status: dict, json_output: bool = False):
    if json_output:
        typer.echo(json.dumps(status, ensure_ascii=False))
        return
    console = out()
    tone = {"linked": "bright_green", "recovery_required": "bright_red"}.get(status["state"], "bright_yellow")
    console.print(Text.assemble(("Disk state  ", "bright_black"), (status["label"], f"bold {tone}")))
    if status.get("root"):
        console.print(Text.assemble(("Folder      ", "bright_black"), status["root"]))
        console.print(Text.assemble(("Files       ", "bright_black"), f'{status["files"]} tracked · revision {status["revision"]}'))
    console.print(Text(status.get("detail", ""), style="bright_black"))
    for path in status.get("changed", [])[:20]:
        console.print(Text("  changed  " + path, style="bright_yellow"))
    for item in status.get("skipped", [])[:20]:
        console.print(Text(f'  skipped  {item["path"]}  ({item["reason"]})', style="bright_black"))


def show_preview(preview: dict):
    console = out()
    action = "WRITE" if preview["op"] == "write" else "ROLLBACK"
    console.print(Text(f"{action} PREVIEW  {preview['id']}  ·  expires {preview['expires'][11:19]} UTC", style="bold bright_cyan"))
    console.print(Text.assemble(("Destination  ", "bright_black"), (preview["root"], "bold")))
    table = Table("Action", "Path", "+", "-", box=None, padding=(0, 2))
    for op in preview["operations"]:
        table.add_row(op["kind"].title(), Text(op["path"]), f'+{op["added"]}', f'-{op["removed"]}')
    console.print(table)
    for op in preview["operations"]:
        for line in op["diff"].splitlines():
            style = "green" if line.startswith("+") else "red" if line.startswith("-") else "cyan" if line.startswith("@") else ""
            console.print(Text(line, style=style))
    for check in preview.get("checks", []):
        style = {"passed": "bright_green", "failed": "bright_red"}.get(check["status"], "bright_yellow")
        console.print(Text.assemble((f'{check["status"].upper():<9}', style), check["name"]))
    if preview.get("gate"):
        gate = preview["gate"]
        console.print(f"Grade {gate['after']}/100   {'PASS' if gate['passed'] else 'HOLD'}")
    for blocker in preview.get("blockers", []):
        console.print(Text("BLOCKED  " + blocker, style="bold bright_red"))
    for note in preview.get("notes", []):
        console.print(Text("NOTE     " + note, style="bright_yellow"))


def show_transaction(tx: dict):
    console = out()
    console.print(Text(f'{tx["kind"].title()} {tx["status"].upper()}  ·  transaction {tx["id"]}', style="bold bright_green"))
    for op in tx["operations"]:
        console.print(Text(f'  {op["kind"]:<8} {op["path"]}'))
    if tx["status"] == "committed" and tx["kind"] == "write":
        console.print(f"Undo later with: islam space orchestrator workspace rollback {tx['id']} --dry-run")


def link_folder(space: Workspace, location: str) -> dict:
    found = space.inspect(location)
    console = out()
    console.print(Text.assemble(("Link folder  ", "bright_black"), (found["root"], "bold")))
    console.print(f'{found["files"]} supported text files will be tracked. Linking reads only; it never writes.')
    for item in found["skipped"][:20]:
        console.print(Text(f'  skipped  {item["path"]}  ({item["reason"]})', style="bright_black"))
    if not typer.confirm("Link this exact folder for verified disk writes?", default=False):
        raise Denied("Cancelled. Nothing was linked.")
    return space.link(found["root"])


@group.command()
@guarded
def link(folder: Annotated[str, typer.Argument(help="Absolute path of an existing local project folder.")]):
    """Create a fresh linked snapshot of a local folder after confirmation."""
    require_terminal()
    with engine() as worker:
        status = link_folder(Workspace(worker.store), folder)
    show_status(status)
    typer.echo(f"Project ID {status['project_id']}")


@group.command()
@guarded
def status(project: Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")],
           json_output: bool = typer.Option(False, "--json", help="Print JSON instead of text.")):
    """Show whether the project is linked and in sync with its folder."""
    with engine() as worker:
        show_status(Workspace(worker.store).status(project), json_output)


@group.command()
@guarded
def refresh(project: Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")],
            replace_snapshot: bool = typer.Option(False, "--replace-snapshot",
                                                               help="Discard snapshot edits not on disk.")):
    """Rescan the folder after outside changes. Earlier runs and evidence are kept."""
    if replace_snapshot:
        require_terminal()
        if not typer.confirm("Replace snapshot edits with the folder contents?", default=False):
            raise Denied("Cancelled. Nothing was changed.")
    with engine() as worker:
        show_status(Workspace(worker.store).refresh(project, replace_snapshot))


@group.command()
@guarded
def preview(run_id: Annotated[str, typer.Argument(help="Run ID or unique prefix.")],
            json_output: bool = typer.Option(False, "--json", help="Print JSON instead of text.")):
    """Read-only. Verify the run in isolation and print the exact disk operations."""
    with engine() as worker:
        result = Workspace(worker.store).preview(run_id)
    if json_output:
        typer.echo(json.dumps(result, ensure_ascii=False))
    else:
        show_preview(result)
        if result["eligible"]:
            typer.echo(f"Apply with: islam space orchestrator workspace apply {run_id} --preview {result['id']}")
    if not result["eligible"]:
        typer.echo(f"Export the reviewed patch instead: islam space orchestrator patch {run_id}")
        raise typer.Exit(EXIT_VERIFICATION)


@group.command("apply")
@guarded
def apply_to_disk(run_id: Annotated[str, typer.Argument(help="Run ID or unique prefix.")],
                  preview_id: str = typer.Option(..., "--preview", help="ID printed by workspace preview.")):
    """Write a previewed, verified run to the linked folder after a typed confirmation."""
    require_terminal()
    with engine() as worker:
        space = Workspace(worker.store)
        with worker.store.connection() as db:
            from .workspace import journal

            found = journal.get(db, "ws_previews", preview_id)
        if found.get("run_id") != run_id:
            raise ValueError("This preview belongs to another run.")
        show_preview(found)
        typer.echo("Save or close these files in your editor before continuing.")
        typed(found["confirmation"])
        show_transaction(space.commit(preview_id, found["confirmation"]))


@group.command()
@guarded
def history(project: Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")],
            json_output: bool = typer.Option(False, "--json", help="Print JSON instead of text.")):
    """List disk transactions for a linked project."""
    with engine() as worker:
        items = Workspace(worker.store).history(project)
    if json_output:
        typer.echo(json.dumps(items, ensure_ascii=False))
        return
    if not items:
        typer.echo("No disk changes recorded.")
        return
    table = Table("Transaction", "Kind", "Status", "Files", "Started (UTC)", box=None)
    for item in items:
        note = " (rolled back)" if item.get("rolled_back") else ""
        table.add_row(item["id"], item["kind"], item["status"] + note, str(len(item["files"])),
                      item["created"][:19].replace("T", " "))
    out().print(table)


@group.command()
@guarded
def rollback(transaction_id: Annotated[str, typer.Argument(help="Transaction ID printed by the write, or by history.")],
             dry_run: bool = typer.Option(False, "--dry-run", help="Create and print a rollback preview only."),
             preview_id: str = typer.Option("", "--preview", help="ID printed by --dry-run.")):
    """Undo the latest disk write. Refused if any target changed afterwards."""
    with engine() as worker:
        space = Workspace(worker.store)
        if dry_run or not preview_id:
            result = space.rollback_preview(transaction_id)
            show_preview(result)
            typer.echo(f"Roll back with: islam space orchestrator workspace rollback {transaction_id} --preview {result['id']}")
            return
        require_terminal()
        with worker.store.connection() as db:
            from .workspace import journal

            found = journal.get(db, "ws_previews", preview_id)
        if found.get("transaction") != transaction_id:
            raise ValueError("This preview belongs to another transaction.")
        show_preview(found)
        typed(found["confirmation"])
        show_transaction(space.rollback(preview_id, found["confirmation"]))


@group.command()
@guarded
def unlink(project: Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")]):
    """Stop disk actions for this project. Files, snapshots and restore points are kept."""
    require_terminal()
    if not typer.confirm("Unlink this folder? Disk actions stop; nothing is deleted.", default=False):
        raise Denied("Cancelled. Nothing was changed.")
    with engine() as worker:
        show_status(Workspace(worker.store).unlink(project))


@group.command()
@guarded
def recover(project: Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")],
            resolve: bool = typer.Option(False, "--resolve",
                                                     help="Accept reviewed files that another program changed.")):
    """Undo an interrupted disk change. Files changed by other programs are kept and reported."""
    with engine() as worker:
        report = Workspace(worker.store).recover(project, resolve)
    for item in report["recovered"]:
        typer.echo(f'{item["id"]}  {item["status"]}')
        for problem in item.get("problems") or []:
            typer.echo(f'  review  {problem["path"]}: {problem["reason"]}')
    show_status(report["status"])
    if report["status"]["state"] == "recovery_required":
        raise typer.Exit(EXIT_RECOVERY)


@group.command()
@guarded
def pair():
    """Print a one-time code that unlocks disk actions in the local web dashboard for 15 minutes."""
    require_terminal()
    with engine() as worker:
        code = Workspace(worker.store).pairing_code()
    typer.echo(f"Disk pairing code (private, single use, 15 minutes): {code}")


@guarded
def create_flow(goal: str, folder: str, model: bool, calls: int | None, seconds: int | None):
    """Plan, approve, run, preview and write: three explicit decisions, never one."""
    from .cli import show_report
    from .missions import transact
    from .quality import savable
    from .workspace import journal, policy

    require_terminal()
    if not model:
        raise ValueError("create writes code with hosted AI. Add --model to allow sending selected "
                         "source with your access token and budget.")
    console = out()
    with engine() as worker:
        space = Workspace(worker.store)
        root = policy.validate_root(folder)
        with worker.store.connection() as db:
            found = next((b for b in journal.bindings(db) if b["state"] == "linked"
                          and policy.inside(root, Path(b["root"])) and policy.inside(Path(b["root"]), root)), None)
        pid = found["project"] if found else link_folder(space, str(root))["project_id"]
        state = space.status(pid)
        if state["state"] != "linked":
            show_status(state)
            raise Conflict(f"Refresh or recover the link first: islam space orchestrator workspace refresh {pid}")
        docker = environments.docker()
        console.print(Text("Step 1 of 3 · Plan", style="bold bright_cyan"))
        console.print("Planning sends eligible source in paid batches. Account limits apply.")
        if not typer.confirm("Send the planning request now?", default=False):
            raise Denied("Cancelled. No request was sent.")
        mission = transact(worker, pid, "create", goal=goal, recipe="autonomous", model=True, tests=docker,
                           seconds=seconds, calls=calls)
        console.print(Text(mission["reason"]))
        console.print(Text("Stages   " + " → ".join(n["stage"] for n in mission["plan"]["nodes"])))
        console.print(Text("Reads    " + ", ".join(mission["focus"])))
        console.print(Text("Creates  " + (", ".join(mission["outputs"]) or "none")))
        console.print(Text(f'Limits   {mission["limits"]["calls"] if mission["limits"]["calls"] is not None else "account-limited"} requests · {str(mission["limits"]["seconds"]) + "s" if mission["limits"]["seconds"] else "no deadline"} · '
                           f'planning cost USD {mission.get("actual_cost", 0):.6f}'))
        if not docker:
            console.print(Text("Docker is unavailable, so the new tests cannot run. You can still save the result, "
                               "but nothing will have proved that it works.", style="bright_yellow"))
        console.print(Text("Step 2 of 3 · Approve the plan", style="bold bright_cyan"))
        if not typer.confirm("Approve and run this plan? Hosted requests use budget.", default=False):
            transact(worker, pid, "reject", mission["id"])
            raise Denied("Plan rejected. Nothing ran.")
        item = transact(worker, pid, "approve", mission["id"])
        worker.executor.shutdown(wait=True)
        item = transact(worker, pid, "resume", mission["id"])
        run = worker.store.run(item["run_id"])
        show_report(console, run)
        if not savable(run):
            raise VerificationFailed(f"The run did not pass verification. Inspect it: islam space orchestrator status {run['id']}")
        console.print(Text("Step 3 of 3 · Write to disk", style="bold bright_cyan"))
        result = space.preview(run["id"])
        show_preview(result)
        if not result["eligible"]:
            raise VerificationFailed("The disk write is blocked. Export the patch: islam space orchestrator patch "
                                     + run["id"])
        typed(result["confirmation"])
        show_transaction(space.commit(result["id"], result["confirmation"]))


@group.command()
@guarded
def deps(project: Annotated[str, typer.Argument(help="Project ID. Run projects to see it.")],
         build: bool = typer.Option(False, "--build", help="Approve and build the test image.")):
    """Show or build the Docker test environment for requirements.txt. Nothing installs on this computer."""
    with engine() as worker:
        files = worker.store.project(project)["files"]
        info = environments.describe(files)
        if not info["packages"]:
            typer.echo("No requirements.txt packages. The default python:3.12-slim test image is used.")
            return
        typer.echo(f'Packages ({len(info["packages"])}): ' + ", ".join(info["packages"]))
        typer.echo(f'Image {info["image"]} · Docker {"available" if info["docker"] else "unavailable"} · '
                   f'{"ready" if info["ready"] else "not built"}')
        if not build:
            return
        require_terminal()
        typer.echo("The build downloads these packages from the internet into a Docker image only.")
        if not typer.confirm("Approve installing exactly these packages into the test image?", default=False):
            raise Denied("Cancelled. Nothing was installed.")
        result = environments.build(files)
        from .store import new_id, now

        with worker.store.connection(write=True) as db:
            record = {"id": new_id(), "image": result["image"], "packages": result["packages"], "approved": now()}
            db.execute("INSERT OR REPLACE INTO journal VALUES (?,?,?,?)",
                       (project, "environment", record["id"], json.dumps(record)))
        typer.echo(f'Ready. Tests for this package list now run in {result["image"]} without network.')
