"""Standalone access ledger for an operator-owned machine. Never contacts the hosted gateway."""

import argparse
import getpass
import hashlib
import json
import re
import secrets
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from .store import base_directory


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def count(n):
    if type(n) is not int or not 0 <= n <= 100000000:
        raise ValueError("Invalid ceiling")
    return n


def money(n):
    if type(n) not in (float, int) or not 0 <= n <= 100:
        raise ValueError("Invalid budget")
    return int(round(n * 1000000))


class Ledger:
    def __init__(self, root, clock=lambda: datetime.now(timezone.utc)):
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.path = root / "control.sqlite3"
        self.clock = clock
        with self.tx() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY CHECK(id=1),owner TEXT,enabled INTEGER,daily INTEGER);
            CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY,token TEXT UNIQUE,state TEXT,quota INTEGER,budget INTEGER,
                monthly INTEGER,lifetime INTEGER,devices INTEGER,expiry TEXT,seen TEXT);
            CREATE TABLE IF NOT EXISTS sessions(name TEXT,device TEXT,PRIMARY KEY(name,device));
            CREATE TABLE IF NOT EXISTS jobs(name TEXT,job TEXT,day TEXT,amount INTEGER,state TEXT,PRIMARY KEY(name,job));
            CREATE TABLE IF NOT EXISTS events(at TEXT,actor TEXT,action TEXT,target TEXT,amount TEXT);
            """)

    @contextmanager
    def tx(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("begin immediate")
            yield db

    def init(self):
        key = secrets.token_hex(32)
        with self.tx() as db:
            if db.execute("select 1 from config").fetchone():
                raise ValueError("Already initialized")
            db.execute("insert into config values(1,?,1,50000)", (digest(key),))
        return key

    def now(self):
        return self.clock().astimezone(timezone.utc).isoformat(timespec="seconds")

    def stats(self, db, u, now):
        n = u["name"]
        totals = db.execute(
            """select count(*),count(*) filter(where day>=?),count(*) filter(where day=?),
        coalesce(sum(amount) filter(where day=?),0),count(*) filter(where state='held') from jobs where name=?""",
            (now[:7], now[:10], now[:10], n),
        ).fetchone()
        labels = [
            digest(row[0])[:12]
            for row in db.execute("select device from sessions where name=?", (n,))
        ]
        sessions = len(labels)
        status = u["state"]
        if status == "active":
            status = (
                "expired"
                if u["expiry"] and u["expiry"] <= now
                else "online"
                if sessions
                else "offline"
            )
        return dict(
            name=n,
            role="user",
            status=status,
            seen=u["seen"],
            quota=u["quota"],
            budget=u["budget"] / 1e6,
            used=totals[2],
            spent=totals[3] / 1e6,
            holds=totals[4],
            month_used=totals[1],
            total=totals[0],
            sessions=sessions,
            labels=labels,
            **{k: u[k] for k in ("monthly", "lifetime", "devices", "expiry")},
        )

    def admin(self, key, op, name="", value=None, quota=3, budget=0.02):
        now = self.now()
        with self.tx() as db:
            cfg = db.execute("select * from config").fetchone()
            if not cfg or not secrets.compare_digest(cfg["owner"], digest(key)):
                raise ValueError("Operator credential required")
            if op == "users":
                users = [
                    self.stats(db, u, now)
                    for u in db.execute("select * from users order by name")
                ]
                return dict(
                    local=True,
                    users=users,
                    enabled=bool(cfg["enabled"]),
                    configured=True,
                    spent=sum(u["spent"] for u in users),
                    daily=cfg["daily"] / 1e6,
                )
            if op == "logs":
                return dict(
                    events=[
                        dict(x)
                        for x in db.execute(
                            "select * from events order by rowid desc limit 100"
                        )
                    ]
                )
            result = {}
            if op == "global":
                db.execute("update config set daily=?", (money(value),))
            elif op in ("shutdown", "resume"):
                db.execute("update config set enabled=?", (op == "resume",))
            else:
                if not re.fullmatch("[a-z][a-z0-9_-]{1,30}", name):
                    raise ValueError("Invalid account name")
                u = db.execute("select * from users where name=?", (name,)).fetchone()
                if op in ("invite", "create"):
                    if u:
                        raise ValueError("Account exists")
                    token = secrets.token_hex(32)
                    db.execute(
                        "insert into users values(?,?,?,?,?,null,null,1,null,null)",
                        (
                            name,
                            digest(token),
                            "pending" if op == "invite" else "active",
                            count(quota),
                            money(budget),
                        ),
                    )
                    result["token"] = token
                elif not u or u["state"] == "revoked":
                    raise ValueError("Unknown or revoked account")
                elif op == "rotate":
                    token = secrets.token_hex(32)
                    db.execute(
                        "update users set token=? where name=?", (digest(token), name)
                    )
                    result["token"] = token
                elif op == "approve" and u["state"] == "pending":
                    db.execute(
                        "update users set state='active',quota=? where name=?",
                        (count(value), name),
                    )
                elif op in ("ban", "unban", "revoke"):
                    if (op == "unban" and u["state"] != "banned") or (
                        op == "ban" and u["state"] != "active"
                    ):
                        raise ValueError("Invalid transition")
                    db.execute(
                        "update users set state=? where name=?",
                        (
                            {"ban": "banned", "unban": "active", "revoke": "revoked"}[
                                op
                            ],
                            name,
                        ),
                    )
                elif op in ("limit", "monthly", "lifetime", "budget", "devices"):
                    field = "quota" if op == "limit" else op
                    v = (
                        None
                        if op in ("monthly", "lifetime") and value == "unlimited"
                        else money(value)
                        if op == "budget"
                        else count(value)
                    )
                    db.execute(f"update users set {field}=? where name=?", (v, name))
                elif op == "expiry":
                    date = None
                    if value != "never":
                        date = datetime.fromisoformat(value)
                        if date.tzinfo is None:
                            raise ValueError("UTC required")
                        date = date.astimezone(timezone.utc).isoformat(
                            timespec="seconds"
                        )
                    db.execute("update users set expiry=? where name=?", (date, name))
                elif op == "end-session":
                    devices = [
                        r[0]
                        for r in db.execute(
                            "select device from sessions where name=?", (name,)
                        )
                        if digest(r[0])[:12] == value
                    ]
                    if len(devices) != 1:
                        raise ValueError("Session not found")
                    db.execute(
                        "delete from sessions where name=? and device=?",
                        (name, devices[0]),
                    )
                elif op != "disconnect":
                    raise ValueError("Unsupported operation")
                if op in ("rotate", "revoke", "ban", "disconnect", "devices", "expiry"):
                    db.execute("delete from sessions where name=?", (name,))
            db.execute(
                "insert into events values(?,?,?,?,?)",
                (now, "operator", op, name, value),
            )
            return result

    def user(self, token, device, op, job="", amount=0):
        if not re.fullmatch("[0-9a-f]{32}", device):
            raise ValueError("Register a random device")
        with self.tx() as db:
            now = self.now()
            u = db.execute(
                "select * from users where token=?", (digest(token),)
            ).fetchone()
            if not u or u["state"] != "active" or (u["expiry"] and u["expiry"] <= now):
                raise ValueError("Access denied")
            n = u["name"]
            existing = db.execute(
                "select 1 from sessions where name=? and device=?", (n, device)
            ).fetchone()
            stats = self.stats(db, u, now)
            if op == "open":
                if not existing and stats["sessions"] >= u["devices"]:
                    raise ValueError("Device ceiling")
                db.execute("insert or ignore into sessions values(?,?)", (n, device))
            elif not existing:
                raise ValueError("Session required")
            elif op == "logout":
                db.execute(
                    "delete from sessions where name=? and device=?", (n, device)
                )
            elif op == "reserve":
                if not re.fullmatch("[0-9a-f]{32}", job):
                    raise ValueError("Invalid job")
                if any(
                    limit is not None and used >= limit
                    for limit, used in [
                        (u["quota"], stats["used"]),
                        (u["monthly"], stats["month_used"]),
                        (u["lifetime"], stats["total"]),
                    ]
                ):
                    raise ValueError("Quota exhausted")
                cfg = db.execute("select * from config").fetchone()
                amount = count(amount)
                total = db.execute(
                    "select coalesce(sum(amount),0) from jobs where day=?", (now[:10],)
                ).fetchone()[0]
                personal = db.execute(
                    "select coalesce(sum(amount),0) from jobs where day=? and name=?",
                    (now[:10], n),
                ).fetchone()[0]
                if (
                    not cfg["enabled"]
                    or total + amount > cfg["daily"]
                    or personal + amount > u["budget"]
                ):
                    raise ValueError("Paused or insufficient budget")
                if db.execute(
                    "select 1 from jobs where name=? and job=?", (n, job)
                ).fetchone():
                    raise ValueError("Duplicate job")
                db.execute(
                    "insert into jobs values(?,?,?,?,'held')",
                    (n, job, now[:10], amount),
                )
            elif op == "settle":
                if not db.execute(
                    "update jobs set state='done',amount=? where name=? and job=? and state='held' and amount>=?",
                    (count(amount), n, job, amount),
                ).rowcount:
                    raise ValueError("Invalid settlement")
            elif op != "usage":
                raise ValueError("Unsupported operation")
            db.execute("update users set seen=? where name=?", (now, n))
            db.execute(
                "insert into events values(?,?,?,?,?)", (now, n, op, n, amount / 1e6)
            )
            return self.stats(
                db, db.execute("select * from users where name=?", (n,)).fetchone(), now
            )


def run_local(ledger, token, device, path):
    from .engine import Engine
    from .sources import folder_files

    _, files = folder_files(str(path))
    job = secrets.token_hex(16)
    user = ledger.user(token, device, "reserve", job)
    engine = Engine(ledger.path.parent / "runs" / user["name"], seed=False)
    try:
        pid = engine.store.add_project(
            Path(path).resolve().name, "editor", files, "local"
        )["id"]
        result = engine.start(pid, "review", "", False, False, background=False)
        ledger.user(token, device, "settle", job)
        return dict(
            run=result["id"],
            status=result["status"],
            findings=len(result["findings"]),
            used=user["used"],
        )
    finally:
        engine.executor.shutdown()


def main():
    import sys

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "action",
        choices=[
            "init",
            "web",
            "create",
            "invite",
            "rotate",
            "open",
            "logout",
            "run",
            "usage",
        ],
    )
    p.add_argument("target", nargs="?")
    args = p.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        p.error("Use a private terminal")
    root = base_directory() / "local-access"
    ledger = Ledger(root)
    op = args.action
    if op == "init":
        print("Local operator key (save now):", ledger.init())
        return
    admin = op in ("web", "create", "invite", "rotate")
    token = getpass.getpass(
        "Local operator key: " if admin else "Local user token: "
    ).strip()
    if op == "web":
        from .operator_ui import launch_operator
        from functools import partial

        launch_operator(9041, partial(ledger.admin, token))
    elif admin:
        print(
            "Local user token (save now):",
            ledger.admin(token, op, args.target or "")["token"],
        )
    else:
        f = root / "device"
        if not f.exists():
            with f.open("x") as out:
                out.write(secrets.token_hex(16))
        device = f.read_text()
        if op == "run" and not args.target:
            p.error("Provide a project directory")
        print(
            json.dumps(
                run_local(ledger, token, device, args.target)
                if op == "run"
                else ledger.user(token, device, op)
            )
        )


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc))
