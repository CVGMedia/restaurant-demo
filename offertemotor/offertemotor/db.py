"""SQLite storage. One file, no server: cheap and enough for 100+ clients."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS clients (
    id            TEXT PRIMARY KEY,          -- slug, e.g. 'warmtepomp-janssens'
    profile_json  TEXT NOT NULL,             -- full ClientProfile
    api_token     TEXT NOT NULL,             -- webhook auth
    active        INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS contacts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id     TEXT NOT NULL REFERENCES clients(id),
    kind          TEXT NOT NULL CHECK (kind IN ('lead','quote')),
    name          TEXT,
    email         TEXT,
    phone         TEXT,
    channel       TEXT NOT NULL DEFAULT 'email',   -- email | whatsapp | console
    details_json  TEXT NOT NULL DEFAULT '{}',      -- form fields / quote info
    quote_value   REAL,                            -- euros, for quotes
    status        TEXT NOT NULL DEFAULT 'open',    -- open | won | lost | handoff | stopped
    qualification_json TEXT NOT NULL DEFAULT '{}',
    followup_step INTEGER NOT NULL DEFAULT 0,
    next_action_at TEXT,                           -- ISO UTC; NULL = nothing scheduled
    created_at    TEXT NOT NULL,
    first_response_at TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    contact_id INTEGER NOT NULL REFERENCES contacts(id),
    direction  TEXT NOT NULL CHECK (direction IN ('in','out','note')),
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alerts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id  TEXT NOT NULL,
    contact_id INTEGER,
    subject    TEXT NOT NULL,
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,                    -- e.g. 'reports-2027-01' once those reports went out
    value TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_contacts_due ON contacts(next_action_at, status);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    _migrate(conn)
    return conn


def _migrate(conn: sqlite3.Connection) -> None:
    """Add columns introduced after the first release to existing databases."""
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(contacts)")}
    if "closed_at" not in cols:                 # when a quote was marked won/lost (for monthly reports)
        conn.execute("ALTER TABLE contacts ADD COLUMN closed_at TEXT")
        conn.commit()


def add_message(conn: sqlite3.Connection, contact_id: int, direction: str, body: str) -> None:
    conn.execute(
        "INSERT INTO messages (contact_id, direction, body, created_at) VALUES (?,?,?,?)",
        (contact_id, direction, body, now_iso()),
    )


def history(conn: sqlite3.Connection, contact_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT direction, body, created_at FROM messages WHERE contact_id=? ORDER BY id",
        (contact_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def get_contact(conn: sqlite3.Connection, contact_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM contacts WHERE id=?", (contact_id,)).fetchone()
    if row is None:
        raise KeyError(f"contact {contact_id} not found")
    return row


def loads(s: str | None) -> dict:
    return json.loads(s) if s else {}
