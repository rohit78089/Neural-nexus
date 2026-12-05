from datetime import date
from fastapi import APIRouter
from .. import config
from ..database import get_db

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health():
    return {"status": "ok", "ai_configured": bool(config.gemini_key()), "model": config.gemini_model()}


@router.get("/activity")
def activity(limit: int = 100):
    with get_db() as db:
        rows = db.execute("SELECT * FROM activity_logs ORDER BY created_at DESC, rowid DESC LIMIT ?", (min(limit, 500),)).fetchall()
    return [dict(r) for r in rows]


@router.get("/stats")
def stats():
    today = date.today().isoformat()
    with get_db() as db:
        c = lambda q, *a: db.execute(q, a).fetchone()[0]
        return {
            "documents": c("SELECT count(*) FROM documents"),
            "tasks": c("SELECT count(*) FROM tasks"),
            "pending": c("SELECT count(*) FROM tasks WHERE status='pending'"),
            "completed": c("SELECT count(*) FROM tasks WHERE status='completed'"),
            "overdue": c("SELECT count(*) FROM tasks WHERE status='pending' AND due_date < ?", today),
            "by_priority": {p: c("SELECT count(*) FROM tasks WHERE status='pending' AND priority=?", p) for p in ("Critical", "High", "Medium", "Low")},
            "upcoming": [dict(r) for r in db.execute(
                "SELECT id,title,due_date,priority FROM tasks WHERE status='pending' AND due_date IS NOT NULL ORDER BY due_date LIMIT 5")],
        }
