"""One place that turns an error into a sentence that says what happened and what to do."""

import errno
import json
import re
import sqlite3

FOLDER_LOCKED = "The app may not write in the folder where it keeps its data. Check the permissions of that folder."
# Answers of the account service.
MESSAGES = {
    "invalid_token": "This token is not valid. Check that you copied all of it, or ask for a new one.",
    "token_ended": "This token does not work any more. The account was removed, or it has a new token. Ask the operator.",
    "device_limit": "This token is already used on another computer. Ask the operator to disconnect it.",
    "pending_approval": "This account is waiting for the operator's approval.",
    "access_denied": "This account is blocked. Contact the operator.",
    "expired": "This token has expired. Ask for a new one.",
    "user_required": "This is an operator token. Paste a user token.",
    "login_required": "Sign in again on this computer.",
    "quota_disabled": "This account has no AI runs. Ask the operator to raise its limit.",
    "no_password_store": "This computer has no password store, so it cannot keep a token. Install one, such as GNOME Keyring, or use the free local check.",
    "service_unreachable": "The AI service did not answer. Check your internet connection, then try again. Free local checks still work.",
    "service_error": "The AI service has a problem. Try again in a few minutes. Free local checks still work.",
    "gateway_unavailable": "The AI service has a problem. Try again in a few minutes. Free local checks still work.",
    "provider_not_configured": "The operator has not set up AI yet. Free local checks still work.",
    "paused": "The operator has paused AI for everyone. Free local checks still work.",
    "daily_limit": "You have used all your AI runs for today. New ones start at midnight (UTC).",
    "budget_limit": "Today's AI budget is used up. It starts again at midnight (UTC).",
    "no_budget": "This account has no AI budget. Ask the operator to raise it.",
    "job_expired": "A new day started (UTC) during this run. Start it again.",
    "monthly_limit": "You have used all your AI runs for this month.",
    "lifetime_limit": "You have used all the AI runs of this account. Ask the operator to raise its limit.",
    "busy": "Another AI request from this account is still running. Wait about two minutes, then try again.",
    "device_required": "This computer could not be identified. Update the app, then sign in again.",
    # Answers to an operator.
    "admin_required": "This needs the operator token. It is not saved on this computer.",
    "unknown_user": "There is no account that this can change. Check the name with islam admin users. A revoked account cannot be changed.",
    "name_taken": "This name is already used. Choose another one. The name of a revoked account cannot be used again.",
    "protected_admin": "The operator account cannot be changed here.",
    "invalid_name": "Use 2 to 31 lowercase letters, digits, - or _ for the name. Start with a letter. The name admin is reserved.",
    "invalid_limit": "Use a whole number, or unlimited where it is allowed.",
    "timezone_required": "Add a timezone to the date, for example 2027-01-31T00:00:00+00:00, or use never.",
    "invalid_expiry": "Use a date with a timezone, for example 2027-01-31T00:00:00+00:00, or never.",
    "invalid_session": "Copy the 12 letters and digits of the session from the list of accounts.",
    "folder_locked": FOLDER_LOCKED,
    "session_missing": "This account has no such session.",
    "unknown_action": "The account service does not know this action. Update the app.",
}
# Codes that are about one request, not about the account.
UNUSABLE = {"empty_response", "response_truncated", "response_unavailable", "empty_or_unexpected_response", "output_withheld",
            "unexpected_response_source", "unknown_cost"}
MISUNDERSTOOD = {"invalid_task", "invalid_batch", "invalid_retry", "invalid_ticket", "invalid_data", "post_only", "too_large",
                 "duplicate_stage", "empty"}
MESSAGES |= dict.fromkeys(UNUSABLE, "The AI gave no usable answer. Try again in a few minutes.")
MESSAGES |= dict.fromkeys(MISUNDERSTOOD, "The AI service did not understand this request. Update the app, then try again.")
MESSAGES |= dict.fromkeys(("upstream_unavailable", "worker_limit", "worker_interrupted", "poll_unavailable", "unknown_hold", "unknown_ticket"),
                          MESSAGES["service_error"])
# The same in one to three words, for a badge. Any other failure means that there was no answer.
STATES = {"access_denied": "Blocked", "expired": "Expired", "pending_approval": "Waiting for approval",
          "invalid_token": "Token not valid", "token_ended": "Token not valid", "login_required": "Signed out",
          "no_password_store": "Not signed in",
          "paused": "Paused", "daily_limit": "No runs left today", "budget_limit": "Budget used up", "quota_disabled": "No runs",
          "monthly_limit": "No runs left this month", "lifetime_limit": "No runs left", "no_budget": "No budget",
          "service_unreachable": "Not reachable", "device_limit": "Used on another computer",
          "service_error": "Not working", "gateway_unavailable": "Not working", "provider_not_configured": "Not set up"}


# A new token or a new sign-in solves these.
SIGN_IN_AGAIN = {"Blocked", "Expired", "Token not valid", "Signed out"}


class NotFound(KeyError):
    """Something with this ID is not in the workspace."""
    def __init__(self, kind: str, identifier: str):
        super().__init__(identifier)
        self.message = f"{kind} {identifier!r} was not found."

    def __str__(self):
        return self.message


# What can go wrong while the app works for a person. An interface shows explain(error) and stays open.
PROBLEMS = (NotFound, ValueError, OSError, RuntimeError, sqlite3.Error)


def explain(error: BaseException) -> str:
    text = str(error)
    if text in MESSAGES:
        return MESSAGES[text]
    if text.startswith("upstream_http_"):
        return MESSAGES["service_error"]
    if re.fullmatch(r"[a-z0-9]+(_[a-z0-9]+)+", text):  # An answer that a newer service can give.
        return f"The AI service refused this: {text.replace('_', ' ')}. Update the app, then try again."
    if isinstance(error, json.JSONDecodeError):
        return f"This is not valid JSON. Look at line {error.lineno}, column {error.colno}."
    if isinstance(error, UnicodeEncodeError):
        return "This text has characters that cannot be saved."
    if isinstance(error, UnicodeDecodeError):
        return "This file is not saved as UTF-8 text."
    if isinstance(error, sqlite3.Error):
        if not isinstance(error, sqlite3.OperationalError):
            return "The app's saved data is damaged. Close the app and open it again. It then starts a new file and keeps the old one."
        if "readonly" in text or "unable to open" in text:
            return FOLDER_LOCKED
        if "full" in text:
            return "The disk is full."
        return f"The app's saved data could not be used: {text}. Close other windows of the app, then try again."
    if not isinstance(error, OSError) or error.errno is None:
        return text
    place = f": {error.filename}" if error.filename else "."
    if getattr(error, "winerror", None) in {32, 33}:
        return f"Another program is using this file. Close it, then try again{place}"
    if getattr(error, "winerror", None) == 123 or error.errno == errno.ENAMETOOLONG:
        return f"This is not the path of a file or folder{place}"
    if error.errno in {errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", None)}:
        return "Another program already uses this port. Choose another one with --port."
    if error.errno == errno.ENOSPC:
        return "The disk is full."
    if isinstance(error, FileNotFoundError):
        return "This file or folder does not exist" + place
    if isinstance(error, FileExistsError):
        return "A file or folder with this name already exists" + place
    if isinstance(error, PermissionError):
        return "The app may not open this file or folder" + place
    if isinstance(error, NotADirectoryError):
        return "This is not a folder" + place
    if isinstance(error, IsADirectoryError):
        return "This is a folder, not a file" + place
    return text
