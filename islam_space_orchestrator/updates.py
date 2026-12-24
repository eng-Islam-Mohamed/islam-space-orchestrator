"""Says when a newer version can be installed. Asks PyPI at most once a day, only reads, and never updates by itself."""

from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
from urllib.request import Request, build_opener

from . import __version__
from .access import NoRedirect
from .store import base_directory

INDEX = "https://pypi.org/simple/islam-space-orchestrator/"  # The list that the installer reads too.
FILE = re.compile(r"islam_space_orchestrator-([0-9.]+)-py3-none-any\.whl")
SITE = "https://eng-islam-mohamed.github.io/islam-space-orchestrator/"
WINDOWS = os.name == "nt"
DAY, HOUR = 86400, 3600


def wanted() -> bool:
    """One choice for this computer, whichever account is signed in."""
    return not (base_directory() / ".no-update-check").exists()


def choose(on: bool):
    mark = base_directory() / ".no-update-check"
    if on:
        mark.unlink(missing_ok=True)
    else:
        mark.parent.mkdir(parents=True, exist_ok=True)
        mark.touch()


def number(version) -> tuple[int, ...]:
    """0.7.5 as numbers that can be compared. Empty for anything else, such as a trial version."""
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6}){2}", version):
        return ()
    return tuple(map(int, version.split(".")))


def newest() -> str:
    """The newest version that can be installed now. Uses the network."""
    request = Request(INDEX, headers={"Accept": "application/vnd.pypi.simple.v1+json"})
    with build_opener(NoRedirect).open(request, timeout=5) as reply:
        files = json.loads(reply.read(4_000_000))["files"]
    return max((match[1] for file in files if not file.get("yanked") and (match := FILE.fullmatch(file["filename"]))),
               key=number)


def recall() -> dict:
    try:
        known = json.loads((base_directory() / "updates.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return known if isinstance(known, dict) else {}


def remember(**known):
    path = base_directory() / "updates.json"
    new = path.with_name(f"updates-{secrets.token_hex(4)}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        new.write_text(json.dumps(known), encoding="utf-8")
        new.replace(path)
    except OSError:
        try:
            new.unlink(missing_ok=True)
        except OSError:
            pass  # The next start asks again.


def look() -> dict:
    """The newer version and the command that installs it, or nothing. Without internet it stays silent."""
    if not wanted():
        return {}
    known, now = recall(), time.time()
    asked, version = known.get("asked"), known.get("version")
    if type(asked) not in (int, float) or not 0 <= now - asked < DAY:
        try:
            version, asked = newest(), now
        except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError, RecursionError):
            asked = now - DAY + HOUR  # Try again in an hour, not at every start.
        remember(asked=asked, version=version)
    if number(version) <= number(__version__):
        return {}
    return {"version": version, "current": __version__, "command": command()}


def command() -> str:
    """The way this copy was installed is also the way to update it."""
    home = Path(sys.prefix)
    if (home / "pipx_metadata.json").exists():
        return "pipx upgrade islam-space-orchestrator"
    if not (home / "uv-receipt.toml").exists() and not (home.parent / "bin" / "islam.cmd").exists():
        return "pip install --upgrade islam-space-orchestrator"
    if WINDOWS:
        return f'powershell -ExecutionPolicy ByPass -c "irm {SITE}install.ps1 | iex"'
    return f"curl -LsSf {SITE}install.sh | sh"
