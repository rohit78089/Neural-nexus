import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
  id TEXT PRIMARY KEY,
  filename TEXT NOT NULL,
  document_type TEXT,
  extracted_text TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activity_logs (
  id TEXT PRIMARY KEY,
  event_type TEXT NOT NULL,
  description TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quizzes (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  subject TEXT NOT NULL,
  difficulty TEXT NOT NULL DEFAULT 'intermediate',
  source_doc_id TEXT,
  source_type TEXT NOT NULL DEFAULT 'topic',
  course_id TEXT,
  generation_source TEXT NOT NULL,
  generation_note TEXT DEFAULT '',
  questions_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quiz_attempts (
  id TEXT PRIMARY KEY,
  quiz_id TEXT NOT NULL,
  answers_json TEXT NOT NULL,
  overall_score INTEGER NOT NULL,
  correct_count INTEGER NOT NULL,
  total_count INTEGER NOT NULL,
  topic_scores_json TEXT NOT NULL,
  weak_topics_json TEXT NOT NULL,
  diagnostic_summary TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS study_plans (
  id TEXT PRIMARY KEY,
  attempt_id TEXT NOT NULL,
  quiz_id TEXT NOT NULL,
  title TEXT NOT NULL,
  objective TEXT NOT NULL,
  weak_topics_json TEXT NOT NULL,
  steps_json TEXT NOT NULL,
  completion_criteria TEXT NOT NULL,
  generation_source TEXT NOT NULL,
  generation_note TEXT DEFAULT '',
  created_at TEXT NOT NULL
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
        # Lightweight migration for databases created before the course catalog.
        quiz_cols = {r[1] for r in db.execute("PRAGMA table_info(quizzes)").fetchall()}
        if "course_id" not in quiz_cols:
            db.execute("ALTER TABLE quizzes ADD COLUMN course_id TEXT")


def log_event(event_type: str, description: str) -> None:
    with get_db() as db:
        db.execute(
            "INSERT INTO activity_logs (id,event_type,description,created_at) VALUES (?,?,?,?)",
            (new_id("evt"), event_type, description, now()),
        )
