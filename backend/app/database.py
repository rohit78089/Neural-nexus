import sqlite3
import uuid
from datetime import datetime, timezone
from contextlib import contextmanager
from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  id TEXT PRIMARY KEY, filename TEXT NOT NULL, document_type TEXT,
  extracted_text TEXT, summary TEXT, created_at TEXT NOT NULL,
  analysis_json TEXT, analysis_source TEXT, analysis_note TEXT
);
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY, document_id TEXT, title TEXT NOT NULL, description TEXT,
  priority TEXT NOT NULL DEFAULT 'Medium', due_date TEXT, status TEXT NOT NULL DEFAULT 'pending',
  evidence TEXT, created_at TEXT NOT NULL,
  dependencies TEXT DEFAULT '[]', next_action TEXT, priority_reason TEXT, due_uncertain INTEGER DEFAULT 0,
  priority_locked INTEGER DEFAULT 0, inferred_date TEXT, inferred_label TEXT, user_edited INTEGER DEFAULT 0, norm_key TEXT
);
CREATE TABLE IF NOT EXISTS workflows (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, objective TEXT, steps_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'active', created_at TEXT NOT NULL, completion_criteria TEXT
);
CREATE TABLE IF NOT EXISTS actions (
  id TEXT PRIMARY KEY, workflow_id TEXT, action_type TEXT NOT NULL, content TEXT NOT NULL,
  approval_status TEXT NOT NULL DEFAULT 'pending', created_at TEXT NOT NULL, title TEXT
);
CREATE TABLE IF NOT EXISTS activity_logs (
  id TEXT PRIMARY KEY, event_type TEXT NOT NULL, description TEXT, created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


@contextmanager
def get_db():
    conn = sqlite3.connect(config.db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_db() as db:
        db.executescript(SCHEMA)
        cols = {r[1] for r in db.execute("PRAGMA table_info(tasks)")}
        for c, t in (("inferred_date", "TEXT"), ("inferred_label", "TEXT"), ("user_edited", "INTEGER DEFAULT 0"), ("norm_key", "TEXT")):
            if c not in cols:
                db.execute(f"ALTER TABLE tasks ADD COLUMN {c} {t}")


def log_event(event_type: str, description: str) -> None:
    with get_db() as db:
        db.execute(
            "INSERT INTO activity_logs (id,event_type,description,created_at) VALUES (?,?,?,?)",
            (new_id("evt"), event_type, description, now()),
        )
