"""Access commands. Never pass credentials as command-line arguments."""
import getpass
import math
import sys
import time
from typing import Annotated

import typer
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich import box

from .access import credential, request
from .messages import MESSAGES

admin = typer.Typer(invoke_without_command=True, help="For the operator: accounts, limits and spending.")
out = Console()


def amount(value: float) -> float:
    if not math.isfinite(value):
        raise typer.BadParameter("Use a number.")
    return value


Name = Annotated[str, typer.Argument(help="Account name. See them with: islam admin users.")]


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
        color = {"expired":"red","pending":"yellow", "online":"green", "offline":"dim", "revoked":"red", "banned":"yellow"}.get(u["status"], "white")
        table.add_row(u["name"], u.get("role","user"), f"[{color}]{u['status']}[/]", f"{u['used']}/{u['quota']}",
                      f"{u['spent']:.8f}", f"{u['budget']:.4f}", (u["seen"] or "")[11:19])
    if name and not table.row_count:
        raise ValueError(f"There is no account named {name!r}. See the names with: islam admin users")
    flag = "[green]ACTIVE[/]" if data["enabled"] and data["configured"] else "[yellow]PAUSED / UNCONFIGURED[/]"
    header = f"[cyan]Hosted AI[/]   {flag}    Today  ${data['spent']:.8f} / ${data['daily']:.4f}"
    return Panel(Group(header, table, "[dim]Last 120s = online    |    UTC reset    |    islam admin --help[/]"),
                 border_style="cyan", title="[bold yellow] ISLAM SPACE  /  ADMIN [/]", padding=(1,1))


@admin.callback()
def dashboard(ctx: typer.Context, watch: bool = typer.Option(False, "--watch", help="Update the panel every 10 seconds. Stop with Ctrl+C.")):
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
    """List every account: online, offline, banned, expired, pending or revoked, with its runs and spending."""
    out.print(board())


@admin.command()
def online():
    """List the accounts that used the app in the last two minutes."""
    out.print(board(online=True))


@admin.command()
def usage(name: Name):
    """Show the state, runs and spending of one account."""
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
def invite(name: Name, budget: float = typer.Option(0.02, min=0, max=100, callback=amount, help="Highest AI spending per day, in US dollars.")):
    """Issue a pending user token. Login requires approval."""
    issue("invite", name, quota=0, budget=budget)


@admin.command()
def pending():
    """List invitations waiting for approval."""
    out.print(board(pending=True))


@admin.command()
def approve(name: Name, limit: int = typer.Option(3, min=0, max=1000, help="AI runs per day.")):
    """Enable a pending invitation with a daily run limit."""
    control("approve", name=name, value=limit)
    out.print(board(name=name))


@admin.command("create-user")
def create_user(name: Annotated[str, typer.Argument(help="A new name: 2 to 31 lowercase letters, digits, - or _.")],
                limit: int = typer.Option(3, min=0, max=1000, help="AI runs per day."),
                budget: float = typer.Option(0.02, min=0, max=100, callback=amount, help="Highest AI spending per day, in US dollars.")):
    """Create an account. Name must use lowercase ASCII, 2-31 characters."""
    issue("create", name, quota=limit, budget=budget)


@admin.command()
def rotate(name: Name):
    """Issue a replacement and invalidate the old token."""
    issue("rotate", name)


@admin.command()
def limit(name: Name, value: Annotated[int, typer.Argument(min=0, max=1000, help="AI runs per day.")]):
    """Change how many AI runs an account has per day."""
    control("limit", name=name, value=value)
    out.print(board(name=name))


@admin.command()
def budget(name: Name, value: Annotated[float, typer.Argument(min=0, max=100, callback=amount, help="US dollars per day.")]):
    """Change how much an account may spend per day."""
    control("budget", name=name, value=value)
    out.print(board(name=name))


@admin.command("global-budget")
def global_budget(value: Annotated[float, typer.Argument(min=0, max=100, callback=amount, help="US dollars per day, for all accounts together.")]):
    """Change how much all accounts together may spend per day."""
    control("global", value=value)
    out.print(board())


@admin.command()
def ban(name: Name):
    """Block an account and sign it out. Undo it with unban."""
    control("ban", name=name)
    out.print(board(name=name))


@admin.command()
def unban(name: Name):
    """Let a blocked account work again. Its owner signs in again with the same token."""
    control("unban", name=name)
    out.print(board(name=name))


@admin.command()
def revoke(name: Name, yes: bool = typer.Option(False, "--yes", help="Do not ask for a confirmation.")):
    """Delete the access of an account for good. Its name cannot be used again. To pause it, use ban."""
    if not yes and sys.stdin.isatty():
        typer.confirm(f"Revoke {name} for good? This cannot be undone", abort=True)
    control("revoke", name=name)
    out.print(board(name=name))


@admin.command()
def shutdown():
    """Block new hosted model calls for everyone."""
    control("shutdown")
    out.print(board())


@admin.command()
def resume():
    """Allow hosted model calls again after shutdown."""
    control("resume")
    out.print(board())


@admin.command("policy")
def policy(name: Name, setting: Annotated[str, typer.Argument(help="monthly, lifetime, devices, expiry, disconnect or end-session.")],
           value: str = typer.Option("", help="A whole number, unlimited, a date with a timezone, never, or a session.")):
    """Set monthly/lifetime, devices, expiry, disconnect or end-session for one hosted user."""
    allowed={"devices","monthly","lifetime","expiry","disconnect","end-session"}
    if setting not in allowed:
        raise ValueError("Use one of these settings: monthly, lifetime, devices, expiry, disconnect, end-session.")
    if setting=="disconnect":
        if value:raise ValueError("Use disconnect without --value.")
        control(setting,name=name)
    else:
        if not value:raise ValueError("Add the new value with --value.")
        if setting in ("devices","monthly","lifetime") and value!="unlimited":
            if not value.isdecimal():raise ValueError("invalid_limit")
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
    from uuid import uuid4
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

UNCONFIRMED = "The account service did not confirm it. To use this account on another computer, ask the operator to disconnect this one."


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
    """Sign in to use AI. Asks for the token you were given, and keeps it in this computer's password store."""
    if not sys.stdin.isatty():
        raise ValueError("Open a terminal window and run this command there, or sign in inside the app.")
    account = authenticate(getpass.getpass("Access token: "))
    out.print(f"Welcome [cyan]{account['name']}[/]  |  {account['used']}/{account['quota']} runs today")


def forget() -> str:
    """Leave the account on this computer. Returns what is left to do, if the service did not answer."""
    switch_profile()
    try:
        request("logout")
        left = ""
    except ValueError as error:
        # A refused token has no session left to close.
        left = "" if str(error) in {"invalid_token", "token_ended", "access_denied", "expired", "login_required"} else UNCONFIRMED
    credential("user", "")
    return left


def logout():
    """Sign out on this computer. The account and its projects stay."""
    if not credential("user"):
        out.print("You are not signed in.")
        return
    left = forget()
    if left:
        out.print(left)
    out.print("Signed out.")


def account_usage():
    """Show whether your account is active, and today's AI runs and spending."""
    from .account import obstacle
    u = request("me")
    problem = obstacle(u)
    out.print(f"{u['name']}    [green]active[/]    {u['used']}/{u['quota']} runs    ${u['spent']:.8f} / ${u['budget']:.4f} UTC daily")
    if problem:
        out.print(f"[yellow]{MESSAGES[problem]}[/]")


def attach(app, orchestrator):
    app.add_typer(admin, name="admin")
    orchestrator.command("login")(login)
    orchestrator.command("logout")(logout)
    orchestrator.command("usage")(account_usage)

