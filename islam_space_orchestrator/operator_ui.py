"""Explicit, short-lived loopback operator session. Never mount on the workspace app."""

import secrets
import time
from pathlib import Path
from starlette.requests import Request
from starlette.responses import FileResponse
from .api import CSP
from .local_api import JSONResponse, LocalApp
from .admin import control
from .messages import MESSAGES, explain


def operator_app(port, session, gateway=control):
    app = LocalApp()
    host = f"127.0.0.1:{port}"
    expires = time.monotonic() + 900
    assets = Path(__file__).with_name("web")

    @app.middleware("http")
    async def guard(req: Request, call_next):
        if req.headers.get("host") != host:
            return JSONResponse({"error": "wrong_host"}, 403)
        if req.method != "GET" and (
            req.headers.get("origin") != "http://" + host
            or not secrets.compare_digest(
                req.headers.get("x-operator", "").encode(), session.encode()
            )
            or time.monotonic() >= expires
        ):
            return JSONResponse(
                {"error": "operator_session_required"},
                403,
                headers={"Cache-Control": "no-store"},
            )
        res = await call_next(req)
        res.headers.update(
            {
                "Cache-Control": "no-store",
                "Content-Security-Policy": CSP,
                "Referrer-Policy": "no-referrer",
            }
        )
        return res

    @app.get("/")
    def index():
        return FileResponse(assets / "operator.html")

    @app.get("/operator.js")
    def script():
        return FileResponse(assets / "operator.js")

    @app.get("/operator.css")
    def style():
        return FileResponse(assets / "operator.css")

    @app.post("/control")
    def call(data: dict):
        nonlocal expires
        op = data.get("op")
        if op == "lock":
            expires = 0
            return {}
        advanced = (
            "monthly",
            "lifetime",
            "expiry",
            "devices",
            "disconnect",
            "end-session",
        )
        if op in advanced:
            import re

            if not re.fullmatch("[a-z][a-z0-9_-]{1,30}", str(data.get("name", ""))):
                return JSONResponse({"error": MESSAGES["invalid_name"]}, 400)
            try:
                capabilities=gateway("users")
                if not (capabilities.get("local") or capabilities.get("policies")):
                    raise ValueError("unknown_action")
                gateway(op, name=data["name"], value=data.get("value"))
                return {"ok": True}
            except (ValueError, TypeError, OverflowError) as error:
                return JSONResponse({"error": explain(error)}, 400)
        if op not in (
            "users",
            "logs",
            "approve",
            "limit",
            "budget",
            "ban",
            "unban",
            "revoke",
            "global",
            "shutdown",
            "resume",
        ):
            return JSONResponse(
                {"error": "Use the private CLI for issuing credentials."}, 400
            )
        options = {}
        if op in ("approve", "limit", "budget", "ban", "unban", "revoke"):
            import re

            if not re.fullmatch("[a-z][a-z0-9_-]{1,30}", str(data.get("name", ""))):
                return JSONResponse({"error": MESSAGES["invalid_name"]}, 400)
            options["name"] = data["name"]
        if op in ("approve", "limit", "budget", "global"):
            val = data.get("value")
            count = op in ("approve", "limit")
            if (
                type(val) not in (int, float)
                or not 0 <= val <= (1000 if count else 100)
                or (count and type(val) != int)
            ):
                return JSONResponse({"error": "Use a whole number from 0 to 1000." if count else "Use an amount from 0 to 100."}, 400)
            options["value"] = val
        try:
            result = gateway(op, **options)
            return result if op in ("users", "logs") else {"ok": True}
        except ValueError as error:
            return JSONResponse({"error": explain(error)}, 400)

    return app


def launch_operator(port, gateway=control):
    import uvicorn

    gateway("users")
    session = secrets.token_urlsafe(24)
    print(f"Open http://127.0.0.1:{port}  |  15 min  |  Ctrl+C to stop")
    print("Local pairing code (private):", session)
    uvicorn.run(
        operator_app(port, session, gateway),
        host="127.0.0.1",
        port=port,
        access_log=False,
    )
