"""Pinned HTTPS endpoint. Admin credentials are never used for inference."""
from http.client import HTTPException
import json
import re
import secrets
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, HTTPRedirectHandler, build_opener

import keyring
from keyring.errors import KeyringError

PROJECT = "fjumqoisxjfpykuqauxf"
SERVICE = "IslamSpace." + PROJECT
URL = f"https://{PROJECT}.supabase.co/functions/v1/orchestrator"
MODEL = "hosted"


class InferenceError(ValueError):
    """A rejected result may still have settled usage."""
    def __init__(self, code, receipt):
        super().__init__(code)
        cost, tokens = receipt.get("cost"), receipt.get("tokens")
        self.cost = cost if type(cost) in (int, float) and 0 <= cost <= 100 else 0
        self.tokens = tokens if type(tokens) is int and tokens >= 0 else 0


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def credential(slot="user", value=None):
    try:
        if value is None:
            return keyring.get_password(SERVICE, slot)
        if value:
            keyring.set_password(SERVICE, slot, value)
        elif keyring.get_password(SERVICE, slot):
            keyring.delete_password(SERVICE, slot)
    except KeyringError as error:
        raise ValueError("no_password_store") from error


def saved_device(path):
    try:
        text = path.read_text(encoding="ascii").strip()
    except (FileNotFoundError, UnicodeDecodeError):
        return ""
    return text if re.fullmatch("[0-9a-f]{32}", text) else ""


def this_device() -> str:
    """The random name of this computer. Made once, and again when its file is damaged."""
    from filelock import FileLock
    from .store import base_directory
    device = base_directory() / ".device"
    try:
        device.parent.mkdir(parents=True, exist_ok=True)
        if not saved_device(device):
            with FileLock(str(device) + ".lock", timeout=5):
                if not saved_device(device):
                    new = device.with_name(".device-" + secrets.token_hex(4))
                    new.write_text(secrets.token_hex(16), encoding="ascii")
                    new.replace(device)
        return saved_device(device)
    except OSError:
        raise ValueError("folder_locked") from None


def usable(op, reply) -> bool:
    """Whether an answer has what the app reads from it. A broken service must not break the app."""
    def number(name):
        return type(reply.get(name)) in (int, float)
    if not isinstance(reply, dict):
        return False
    if op in {"me", "login"}:
        return isinstance(reply.get("name"), str) and all(map(number, ("used", "quota", "spent", "budget")))
    if op in {"infer", "poll"}:
        return isinstance(reply.get("pending"), str) or isinstance(reply.get("content"), str) and number("cost") and number("tokens")
    listed = {"users": "users", "logs": "events"}.get(op)
    return not listed or isinstance(reply.get(listed), list)


def request(op, *, admin=False, token=None, **fields):
    token = token or credential("admin" if admin else "user")
    if not token:
        raise ValueError("admin_required" if admin else "Sign in first. Run: islam login")
    if not re.fullmatch(r"iso_(adm|usr)_[0-9a-f]{64}", token):
        raise ValueError("invalid_token")
    if not admin:
        fields.setdefault("device",this_device())
    if op == "infer":
        fields["background"] = True
    body = json.dumps({"op": op, **fields}, ensure_ascii=False, separators=(",", ":")).encode()
    req = Request(URL, body, {"Content-Type": "application/json", "Authorization": "Bearer " + token})
    def send():
        # A connection that fails before any reply is retried twice. Safe for paid calls:
        # the gateway refuses a repeated stage key, so a request that did arrive is never charged twice.
        for attempt in range(3):
            try:
                with build_opener(NoRedirect).open(req, timeout=30 if op == "infer" else 15) as res:
                    return json.loads(res.read(600000))
            except HTTPError:
                raise
            except URLError as exc:
                if attempt == 2 or op not in {"infer", "poll", "me", "heartbeat"} or isinstance(exc.reason, TimeoutError):
                    raise
                time.sleep(2 + attempt * 3)

    try:
        reply = send()
        if not usable(op, reply):
            if op == "poll":
                raise InferenceError("poll_unavailable", {})
            raise ValueError("service_error")
        return reply
    except HTTPError as exc:
        if op in {"infer","poll"} and exc.code == 546:
            exc.close()
            raise InferenceError("worker_limit", {}) from None
        try:
            receipt = json.loads(exc.read(4096))
            message = receipt.get("error", "")
        except (ValueError, AttributeError):
            message = ""
        if message == "invalid_token" and op != "login" and not admin:
            message = "token_ended"  # It worked at the sign-in, so its account was removed or has a new token.
        if op in {"infer","poll"} and isinstance(message, str) and re.fullmatch("[a-z0-9_]{1,64}", message):
            raise InferenceError(message, receipt) from None
        raise ValueError(message if re.fullmatch("[a-z0-9_]{1,64}", str(message)) else "service_error") from None
    except (URLError, OSError, HTTPException, json.JSONDecodeError, UnicodeDecodeError, RecursionError):
        if op == "poll":
            raise InferenceError("poll_unavailable", {}) from None
        raise ValueError("service_unreachable") from None


def heartbeat():
    stop = threading.Event()
    def pulse():
        while not stop.is_set():
            try:
                if credential():
                    request("heartbeat")
            except ValueError:
                pass  # Offline or refused for now. The next pulse asks again.
            stop.wait(45)
    threading.Thread(target=pulse, daemon=True).start()
    return stop



LONGEST_ANSWER, LONGEST_SILENCE = 1800, 300  # Seconds between the questions. After that the answer is given up.


def wait_for_result(result, token, checkpoint):
    """Only poll a previously accepted request. Never resubmit its inputs."""
    if not isinstance(result, dict) or "pending" not in result:
        return result
    ticket = result["pending"]
    if not isinstance(ticket, str) or not re.fullmatch("[a-f0-9-]{36}", ticket):
        raise ValueError("invalid_ticket")
    delay, waited, silent = 1, 0, 0
    while waited < LONGEST_ANSWER and silent < LONGEST_SILENCE:
        checkpoint()
        time.sleep(delay)
        checkpoint()
        waited += delay
        try:
            reply = request("poll", token=token, ticket=ticket)
        except InferenceError as error:
            if str(error) not in {"worker_limit", "poll_unavailable", "gateway_unavailable"}:
                raise
            silent += delay
            delay = min(delay * 2, 10)
            continue
        silent = 0
        if not isinstance(reply, dict) or "pending" not in reply:
            return reply
        if reply["pending"] != ticket:
            raise ValueError("invalid_ticket")
        delay = min(delay + 1, 2)
    raise InferenceError("worker_interrupted", {})
