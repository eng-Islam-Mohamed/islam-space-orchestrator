"""Sign-in state and saved choices, shared by the terminal console and the web dashboard.

Choices live beside the workspace database, so each signed-in person keeps their own.
AI is on for anyone who is signed in, until they turn it off.
"""

import json

from . import access

CHOICES = ("ai", "docker", "notice")
MESSAGES = {
    "invalid_token": "This token is not valid. Check that you copied all of it, or ask for a new one.",
    "device_limit": "This token is already used on another computer. Ask the operator to disconnect it.",
    "pending_approval": "This account is waiting for the operator's approval.",
    "access_denied": "This account is blocked. Contact the operator.",
    "expired": "This token has expired. Ask for a new one.",
    "user_required": "This is an operator token. Paste a user token.",
    "login_required": "Sign in again on this computer.",
}


def recall(engine) -> dict:
    try:
        saved = json.loads((engine.store.database.parent / "choices.json").read_text(encoding="utf-8"))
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
    temporary.replace(path)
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
            "docker_choice": saved.get("docker"), "notice": saved.get("notice", False)}


def usage(engine) -> dict:
    """Today's runs and spending, or the reason they are unavailable. Uses the network."""
    if not signed_in(engine):
        return {}
    try:
        return access.request("me")
    except ValueError as error:
        return {"error": MESSAGES.get(str(error), str(error))}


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
            raise ValueError(MESSAGES.get(str(error), str(error))) from None
        engine.switch(state_directory())
    finally:
        engine.switching = False
    remember(engine, ai=None)
    return {**account, "project_id": unpack(engine, luggage) if luggage else None}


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
