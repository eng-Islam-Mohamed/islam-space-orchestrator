"""Access commands. Never pass credentials as command-line arguments."""
import getpass
import sys
import time

import typer
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich import box

from .access import credential, request

admin = typer.Typer(invoke_without_command=True, help="Manage hosted access and UTC daily limits.")
out = Console()


def control(op, **kwargs):
    return request(op, admin=True, **kwargs)


def board(online=False, name=None, pending=False):
    data = control("users")
    table = Table(box=box.SIMPLE, expand=True, header_style="bold cyan")
    for col in ["USER", "ROLE", "ACCESS", "RUNS", "USD incl. holds", "LIMIT", "LAST UTC"]:
        table.add_column(col)
    for u in data["users"]:
        if pending and u["status"] != "pending":
            continue
        if (name and u["name"] != name) or (online and u["status"] != "online"):
            continue
        color = {"expired":"red","pending":"yellow", "online":"green", "offline":"dim", "revoked":"red", "banned":"yellow"}[u["status"]]
        table.add_row(u["name"], u.get("role","user"), f"[{color}]{u['status']}[/]", f"{u['used']}/{u['quota']}",
                      f"{u['spent']:.8f}", f"{u['budget']:.4f}", (u["seen"] or "")[11:19])
    if name and not table.row_count:
        raise ValueError("Unknown user.")
    flag = "[green]ACTIVE[/]" if data["enabled"] and data["configured"] else "[yellow]PAUSED / UNCONFIGURED[/]"
    header = f"[cyan]Hosted AI[/]   {flag}    Today  ${data['spent']:.8f} / ${data['daily']:.4f}"
    return Panel(Group(header, table, "[dim]Last 120s = online    |    UTC reset    |    Islam admin --help[/]"),
                 border_style="cyan", title="[bold yellow] ISLAM SPACE  /  ADMIN [/]", padding=(1,1))


@admin.callback()
def dashboard(ctx: typer.Context, watch: bool = typer.Option(False, "--watch")):
    """Show the control panel. Use --watch for live updates."""
    if ctx.invoked_subcommand:
        return
    if not watch:
        out.print(board())
        return
    with Live(board(), console=out, auto_refresh=False) as live:
        while True:
            time.sleep(10)
            live.update(board(), refresh=True)


@admin.command()
def users():
    out.print(board())


@admin.command()
def online():
    out.print(board(online=True))


@admin.command()
def usage(name: str):
    out.print(board(name=name))


@admin.command()
def logs():
    """Recent actions and inference receipts, without source or prompts."""
    table = Table("UTC", "Operator", "Account", "Action", "Value", "USD", box=box.SIMPLE, header_style="bold cyan")
    for event in control("logs")["events"]:
        amount = "-" if event["cost"] is None else f"{event['cost']:.8f}"
        table.add_row(event["at"][:19].replace("T"," "), event.get("actor") or "-", event["target"] or "global", event["action"], str(event.get("amount") if event.get("amount") is not None else "-"), amount)
    out.print(table)


def issue(action, name, **fields):
    token = control(action, name=name, **fields)["token"]
    out.print(f"[green]{name}[/]  Copy this token now. Use rotate if lost.")
    typer.echo(token)


@admin.command()
def invite(name: str, budget: float = typer.Option(0.02, min=0, max=100)):
    """Issue a pending user token. Login requires approval."""
    issue("invite", name, quota=0, budget=budget)


@admin.command()
def pending():
    """List invitations waiting for approval."""
    out.print(board(pending=True))


@admin.command()
def approve(name: str, limit: int = typer.Option(3, min=0, max=1000)):
    """Enable a pending invitation with a daily run limit."""
    control("approve", name=name, value=limit)
    out.print(board(name=name))


@admin.command("create-user")
def create_user(name: str, limit: int = typer.Option(3, min=0, max=1000),
                budget: float = typer.Option(0.02, min=0, max=100)):
    """Create an account. Name must use lowercase ASCII, 2-31 characters."""
    issue("create", name, quota=limit, budget=budget)


@admin.command()
def rotate(name: str):
    """Issue a replacement and invalidate the old token."""
    issue("rotate", name)


@admin.command()
def limit(name: str, value: int):
    control("limit", name=name, value=value)
    out.print(board(name=name))


@admin.command()
def budget(name: str, value: float):
    control("budget", name=name, value=value)
    out.print(board(name=name))


@admin.command("global-budget")
def global_budget(value: float):
    control("global", value=value)
    out.print(board())


def register_action(action):
    @admin.command(action)
    def change(name: str):
        control(action, name=name)
        out.print(board(name=name))


for action in ["ban","unban","revoke"]:
    register_action(action)


@admin.command()
def shutdown():
    """Block new hosted model calls for everyone."""
    control("shutdown")
    out.print(board())


@admin.command()
def resume():
    control("resume")
    out.print(board())


@admin.command("policy")
def policy(name:str, setting:str, value:str=""):
    """Set monthly/lifetime, devices, expiry, disconnect or end-session for one hosted user."""
    allowed={"devices","monthly","lifetime","expiry","disconnect","end-session"}
    if setting not in allowed:
        raise ValueError("Unknown account policy.")
    if setting=="disconnect":
        if value:raise ValueError("disconnect takes no value.")
        control(setting,name=name)
    else:
        if not value:raise ValueError("Provide an explicit policy value.")
        if setting in ("devices","monthly","lifetime") and value!="unlimited":
            value=int(value)
        control(setting,name=name,value=value)
    user=next(u for u in control("users")["users"] if u["name"]==name)
    import json
    typer.echo(json.dumps(user,indent=2))

@admin.command("web")
def operator(port:int=typer.Option(9041,min=1024,max=65535)):
    """Open a separate, 15-minute local administration session."""
    from .operator_ui import launch_operator
    launch_operator(port)


def switch_profile(name=""):
    from .store import base_directory
    from .server import current,probe
    from uuid import uuid4
    if probe(current()):
        raise ValueError("Stop the background server before switching accounts.")
    root=base_directory()
    root.mkdir(parents=True,exist_ok=True)
    pointer=root/'.active-profile'
    if name:
        import re
        if not re.fullmatch('[a-z][a-z0-9_-]{1,30}',name):
            raise ValueError("Invalid account name")
        tmp=root/uuid4().hex
        tmp.write_text(name)
        tmp.replace(pointer)
    else:
        pointer.unlink(missing_ok=True)

def authenticate(token):
    """Validate a user token, select its workspace and save it in the OS credential store."""
    token = token.strip()
    if not token.startswith("iso_usr_"):
        raise ValueError("A user token is required. It starts with iso_usr_.")
    account = request("login", token=token)
    switch_profile(account["name"])
    credential("user", token)
    return account


def login():
    """Save a user token in the OS credential store after validation."""
    if not sys.stdin.isatty():
        raise ValueError("Use an interactive terminal.")
    account = authenticate(getpass.getpass("Access token: "))
    out.print(f"Welcome [cyan]{account['name']}[/]  |  {account['used']}/{account['quota']} runs today")


def logout():
    """Forget this device's user credential."""
    switch_profile()
    try:
        request("logout")
    except ValueError:
        out.print("Remote logout not confirmed. Ask the operator to disconnect this device.")
    credential("user", "")
    out.print("Signed out.")


def account_usage():
    """Show today's AI runs and spending for your account."""
    u = request("me")
    out.print(f"{u['name']}    {u['used']}/{u['quota']} runs    ${u['spent']:.8f} / ${u['budget']:.4f} UTC daily")


def attach(app, orchestrator):
    app.add_typer(admin, name="admin")
    orchestrator.command("login")(login)
    orchestrator.command("logout")(logout)
    orchestrator.command("usage")(account_usage)

