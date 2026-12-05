import json
from fastapi import APIRouter
from .. import config
from ..database import get_db
from ..services.coach_service import classify_mastery, compute_overall_risk

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health():
    return {"status": "ok", "ai_configured": bool(config.gemini_key()), "model": config.gemini_model()}


@router.get("/activity")
def activity(limit: int = 100):
    with get_db() as db:
        rows = db.execute(
            "SELECT * FROM activity_logs ORDER BY created_at DESC, rowid DESC LIMIT ?",
            (min(limit, 500),),
        ).fetchall()
    return [dict(r) for r in rows]


@router.get("/stats")
def stats():
    with get_db() as db:
        docs_count = db.execute("SELECT count(*) FROM documents").fetchone()[0]
        attempts = db.execute("SELECT * FROM quiz_attempts ORDER BY created_at DESC, rowid DESC").fetchall()
        plans = db.execute("SELECT steps_json FROM study_plans ORDER BY created_at DESC, rowid DESC").fetchall()

        quizzes_taken = len(attempts)
        avg_score = round(sum(a["overall_score"] for a in attempts) / quizzes_taken) if quizzes_taken else 0
        latest = attempts[0] if attempts else None
        topic_mastery = json.loads(latest["topic_scores_json"]) if latest else []
        for t in topic_mastery:
            status, risk = classify_mastery(t["percentage"])
            t["status"] = status
            t["risk_level"] = risk
        weak_topics = [t["topic"] for t in topic_mastery if t["status"] in ("Weak", "Medium")]
        risk_score, risk_level = compute_overall_risk(topic_mastery, latest["overall_score"] if latest else 0)

        active_plan_progress = 0
        if plans:
            steps = json.loads(plans[0]["steps_json"])
            done = sum(1 for s in steps if s.get("completed"))
            active_plan_progress = round(100 * done / len(steps)) if steps else 0

        return {
            "documents": docs_count,
            "coach": {
                "quizzes_taken": quizzes_taken,
                "avg_score": avg_score,
                "risk_score": risk_score,
                "risk_level": risk_level,
                "weak_topics_count": len(weak_topics),
                "weak_topics": weak_topics,
                "active_plan_progress": active_plan_progress,
                "topic_mastery": topic_mastery,
                "latest_attempt_id": latest["id"] if latest else None,
            },
        }
