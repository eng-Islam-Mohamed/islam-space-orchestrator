"""Pinned HTTPS endpoint. Admin credentials are never used for inference."""
import json
import re
import threading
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
        raise ValueError("Enable an OS credential store to use hosted access.") from error


def request(op, *, admin=False, token=None, **fields):
    token = token or credential("admin" if admin else "user")
    if not token:
        raise ValueError("Admin credential unavailable." if admin else "Run Islam space orchestrator login first.")
    if not re.fullmatch(r"iso_(adm|usr)_[0-9a-f]{64}", token):
        raise ValueError("Invalid token format.")
    if not admin:
        import secrets
        from .store import base_directory
        root=base_directory()
        root.mkdir(parents=True,exist_ok=True)
        device=root/".device"
        if not device.exists():
            from filelock import FileLock
            with FileLock(str(device)+".lock",timeout=5):
                if not device.exists():
                    device.write_text(secrets.token_hex(16),encoding="ascii")
        fields.setdefault("device",device.read_text(encoding="ascii").strip())
    body = json.dumps({"op": op, **fields}, ensure_ascii=False, separators=(",", ":")).encode()
    req = Request(URL, body, {"Content-Type": "application/json", "Authorization": "Bearer " + token})
    try:
        with build_opener(NoRedirect).open(req, timeout=140 if op == "infer" else 15) as res:
            return json.loads(res.read(600000))
    except HTTPError as exc:
        try:
            receipt = json.loads(exc.read(4096))
            message = receipt.get("error", "")
        except (ValueError, AttributeError):
            message = ""
        if op == "infer" and isinstance(message, str) and re.fullmatch("[a-z0-9_]{1,64}", message):
            raise InferenceError(message, receipt) from None
        raise ValueError(message if re.fullmatch("[a-z0-9_]{1,64}", str(message)) else f"Gateway HTTP {exc.code}") from None
    except (URLError, OSError, ValueError):
        raise ValueError("Gateway unreachable or invalid response. No automatic retry.") from None


def heartbeat():
    stop = threading.Event()
    def pulse():
        while not stop.is_set():
            try:
                if credential():
                    request("heartbeat")
                stop.wait(45)
            except ValueError:
                return
    threading.Thread(target=pulse, daemon=True).start()
    return stop

