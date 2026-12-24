"""Additive SQLite schema for bindings, previews and disk transactions."""

import json

from ..messages import NotFound

SCHEMA = 1
PENDING = {"prepared", "writing", "verifying", "restoring", "recovery_required"}


def migrate(store):
    """Idempotent and additive. Existing tables and historical records are untouched."""
    with store.connection(write=True) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS ws_meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ws_bindings (id TEXT PRIMARY KEY, project TEXT NOT NULL, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ws_previews (id TEXT PRIMARY KEY, binding TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ws_transactions (id TEXT PRIMARY KEY, binding TEXT NOT NULL,
                seq INTEGER NOT NULL, data TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS ws_pairing (id TEXT PRIMARY KEY, data TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS ws_bindings_project ON ws_bindings(project);
            CREATE INDEX IF NOT EXISTS ws_transactions_binding ON ws_transactions(binding, seq);
        """)
        row = db.execute("SELECT v FROM ws_meta WHERE k='schema'").fetchone()
        if row and int(row[0]) > SCHEMA:
            raise ValueError("This workspace was written by a newer version. Upgrade before using disk editing.")
        db.execute("INSERT OR REPLACE INTO ws_meta VALUES ('schema', ?)", (str(SCHEMA),))


def put(db, table: str, record: dict, **columns):
    names = ["id", *columns, "data"]
    values = [record["id"], *columns.values(), json.dumps(record, ensure_ascii=False)]
    db.execute(f"INSERT OR REPLACE INTO {table} ({','.join(names)}) VALUES ({','.join('?' * len(names))})", values)


def get(db, table: str, identifier: str) -> dict:
    row = db.execute(f"SELECT data FROM {table} WHERE id = ?", (identifier,)).fetchone()
    if row is None:
        raise NotFound({"ws_transactions": "Disk change", "ws_previews": "Preview"}.get(table, "Item"), identifier)
    return json.loads(row[0])


def binding_for(db, project: str) -> dict | None:
    rows = db.execute("SELECT data FROM ws_bindings WHERE project = ? ORDER BY rowid DESC", (project,)).fetchall()
    records = [json.loads(row[0]) for row in rows]
    return next((item for item in records if item["state"] == "linked"), records[0] if records else None)


def bindings(db) -> list[dict]:
    return [json.loads(row[0]) for row in db.execute("SELECT data FROM ws_bindings")]


def transactions(db, binding: str) -> list[dict]:
    rows = db.execute("SELECT data FROM ws_transactions WHERE binding = ? ORDER BY seq DESC", (binding,))
    return [json.loads(row[0]) for row in rows]


def save_transaction(db, record: dict):
    put(db, "ws_transactions", record, binding=record["binding"], seq=record["seq"])


def next_seq(db, binding: str) -> int:
    row = db.execute("SELECT COALESCE(MAX(seq), 0) FROM ws_transactions WHERE binding = ?", (binding,)).fetchone()
    return row[0] + 1


def claim_preview(db, identifier: str) -> bool:
    """Atomically consume a preview. Returns False when it was already used."""
    return db.execute("UPDATE ws_previews SET used = 1 WHERE id = ? AND used = 0", (identifier,)).rowcount == 1
