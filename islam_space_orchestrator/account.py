"""Sign-in state and saved choices, shared by the terminal console and the web dashboard.

Choices live beside the workspace database, so each signed-in person keeps their own.
AI is on for anyone who is signed in, until they turn it off.
"""

import json
import time

from . import access, updates
from .messages import MESSAGES, SIGN_IN_AGAIN, STATES, explain

CHOICES = ("ai", "docker", "notice")
HOLD = .0055  # The service keeps this much aside for one request.


def choices_saved(engine) -> int:
    """When the choices were last saved, so that every open window can follow a change."""
    try:
        return (engine.store.database.parent / "choices.json").stat().st_mtime_ns
    except OSError:
        return 0


def patiently(action):
    """Windows refuses a file for a moment while another window reads or saves it."""
    for wait in (.02, .05, .1, .2):
        try:
            return action()
        except PermissionError:
            time.sleep(wait)
    return action()


def recall(engine) -> dict:
    return read_choices(engine.store.database.parent)


def read_choices(folder) -> dict:
    try:
        saved = json.loads(patiently(lambda: (folder / "choices.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return {}
    return {key: saved[key] for key in CHOICES if isinstance(saved.get(key), bool)} if isinstance(saved, dict) else {}


def remember(engine, **choices) -> dict:
    """Save choices. None forgets one, which returns it to automatic."""
    if set(choices) - set(CHOICES) or any(not isinstance(value, bool | None) for value in choices.values()):
        raise ValueError("Unknown preference.")
    saved = {key: value for key, value in {**recall(engine), **choices}.items() if value is not None}
    path = engine.store.database.parent / "choices.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(saved), encoding="utf-8")
    patiently(lambda: temporary.replace(path))
    return saved


def signed_in(engine) -> bool:
    if engine.local_root is None:
        return False  # A workspace opened from a custom path never spends the saved account's budget.
    try:
        return bool(access.credential())
    except ValueError:
        return False


def status(engine) -> dict:
    """What the interfaces need to say whether AI is on, and why."""
    saved = recall(engine)
    ready = signed_in(engine)
    root = engine.store.database.parent
    return {"signed_in": ready, "name": root.name if root.parent.name == "profiles" else "",
            "ai": ready and saved.get("ai", True), "ai_choice": saved.get("ai"),
            "docker_choice": saved.get("docker"), "notice": saved.get("notice", False),
            "updates": updates.wanted(), "warning": engine.store.warning}


def news(engine) -> dict:
    """The newer version, if there is one. Only for a normal installation: a container is updated in another way."""
    return updates.look() if engine.local_root else {}


def saved_name() -> str:
    """The name of the account that this computer uses."""
    from .store import state_directory
    root = state_directory()
    return root.name if root.parent.name == "profiles" else ""


def usage(engine) -> dict:
    return look() if signed_in(engine) else {}


def look() -> dict:
    """Today's runs and spending, and why AI cannot be used now, if so. Uses the network. Empty without an account."""
    try:
        if not access.credential():
            return {}
        receipt = access.request("me")
    except ValueError as error:
        state = STATES.get(str(error), "Not working")
        return {"error": explain(error), "state": state, "sign_in": state in SIGN_IN_AGAIN}
    code = obstacle(receipt)
    return {**receipt, "error": MESSAGES[code], "state": STATES[code]} if code else receipt


def obstacle(receipt: dict) -> str:
    """The refusal that the next AI run of an active account would get, or nothing."""
    if not receipt.get("configured", True):
        return "provider_not_configured"
    if receipt.get("refusal") in STATES:
        return receipt["refusal"]  # The service also knows the limits that it does not send.
    if not receipt.get("enabled", True):
        return "paused"
    if receipt["quota"] == 0:
        return "quota_disabled"
    if receipt["used"] >= receipt["quota"]:
        return "daily_limit"
    if receipt["budget"] < HOLD:
        return "no_budget"
    return "budget_limit" if receipt["spent"] + HOLD > receipt["budget"] else ""


def reason(error: ValueError) -> str:
    """Why a run was refused, in the words of the account. A refused request does not know the whole reason."""
    code = str(error)
    if code in {"unknown_ticket", "daily_limit", "monthly_limit", "lifetime_limit", "budget_limit"}:
        now = look()
        # An open request also gets lost by accident. Only an account that lost its access explains it.
        if now.get("sign_in") or code != "unknown_ticket" and now.get("error") and now["state"] not in {"Not reachable", "Not working"}:
            return now["error"]
    return explain(error)


def sign_in(engine, token: str, project_id: str | None = None) -> dict:
    """Validate a user token, then move this running session to that person's workspace.

    A project opened before signing in comes along. Projects of another account never do.
    """
    from .admin import authenticate
    from .store import state_directory

    if engine.busy():
        raise ValueError("Wait for the current analysis to finish, then sign in.")
    guest = engine.store.database.parent.parent.name != "profiles"
    luggage = pack(engine, project_id) if guest and project_id else None
    engine.switching = True
    try:
        try:
            account = authenticate(token)
        except ValueError as error:
            raise ValueError(explain(error)) from None
        engine.switch(state_directory())
    finally:
        engine.switching = False
    remember(engine, ai=None)
    return {**account, "project_id": unpack(engine, luggage) if luggage else None}


def sign_out(engine) -> str:
    """Leave the account and return this running session to the workspace without an account."""
    from .admin import forget
    from .store import state_directory

    if engine.busy():
        raise ValueError("Wait for the current analysis to finish, then sign out.")
    engine.switching = True
    try:
        left = forget()
        engine.switch(state_directory())
    finally:
        engine.switching = False
    remember(engine, ai=False)
    return left


def pack(engine, project_id: str) -> dict | None:
    try:
        project = engine.store.project(project_id)
    except KeyError:
        return None
    if project["source"] == "example":
        return None
    if project["source"] == "linked":
        from .workspace import Workspace
        project["root"] = Workspace(engine.store).status(project_id).get("root")
    return project


def unpack(engine, project: dict) -> str:
    for item in engine.overview()["projects"]:
        if (item["name"], item["source"], item.get("label")) == (project["name"], project["source"], project.get("label")):
            if project["source"] != "linked":
                return item["id"]
    if project.get("root"):
        from .workspace import Workspace
        try:
            return Workspace(engine.store).link(project["root"])["project_id"]
        except (OSError, ValueError):
            pass  # Fall back to a copy, which still can be analyzed.
    source = "local" if project["source"] == "linked" else project["source"]
    return engine.store.add_project(project["name"], source, project["files"], project.get("label", ""))["id"]
