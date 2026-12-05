import json
from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from ..database import get_db, log_event, new_id, now
from ..schemas import QuizGenerateIn, QuizSubmitIn, StudyPlanGenerateIn, StudyStepPatchIn
from ..services.coach_service import (
    PRESETS,
    classify_mastery,
    compute_overall_risk,
    generate_quiz,
    generate_study_plan,
    grade_quiz,
)
from ..services.course_service import catalog_size, categories, get_course, search_courses
from ..services.export_service import build_ics

router = APIRouter(prefix="/api/coach", tags=["coach"])


def _row_get(row, key: str, default=None):
    return row[key] if row is not None and key in row.keys() else default


def _course_for_row(row, key: str = "course_id") -> Optional[dict]:
    return get_course(_row_get(row, key))


def _public_questions(questions: list) -> list:
    return [
        {
            "id": q["id"],
            "topic": q["topic"],
            "difficulty": q["difficulty"],
            "question": q["question"],
            "options": q["options"],
        }
        for q in questions
    ]


def _quiz_row(r) -> dict:
    questions = json.loads(r["questions_json"])
    course = _course_for_row(r)
    return {
        "id": r["id"],
        "title": r["title"],
        "subject": r["subject"],
        "difficulty": r["difficulty"],
        "source_doc_id": r["source_doc_id"],
        "source_type": r["source_type"],
        "course_id": _row_get(r, "course_id"),
        "course": course,
        "generation_source": r["generation_source"],
        "generation_note": r["generation_note"],
        "question_count": len(questions),
        "topics": sorted({q["topic"] for q in questions}),
        "questions": _public_questions(questions),
        "created_at": r["created_at"],
    }


def _attempt_row(r, quiz_row=None) -> dict:
    answers = json.loads(r["answers_json"])
    topic_scores = json.loads(r["topic_scores_json"])
    for t in topic_scores:
        status, risk = classify_mastery(t["percentage"])
        t["status"] = status
        t["risk_level"] = risk
    weak_topics = [t["topic"] for t in topic_scores if t["status"] in ("Weak", "Medium")]
    risk_score, risk_level = compute_overall_risk(topic_scores, r["overall_score"])
    course = _course_for_row(quiz_row) if quiz_row else None
    out = {
        "id": r["id"],
        "quiz_id": r["quiz_id"],
        "quiz_title": quiz_row["title"] if quiz_row else "Diagnostic Quiz",
        "subject": quiz_row["subject"] if quiz_row else "General",
        "course_id": _row_get(quiz_row, "course_id") if quiz_row else None,
        "course": course,
        "overall_score": r["overall_score"],
        "correct_count": r["correct_count"],
        "total_count": r["total_count"],
        "risk_score": risk_score,
        "risk_level": risk_level,
        "topic_scores": topic_scores,
        "weak_topics": weak_topics,
        "diagnostic_summary": r["diagnostic_summary"],
        "created_at": r["created_at"],
    }
    if quiz_row:
        questions = json.loads(quiz_row["questions_json"])
        out["items"] = grade_quiz(questions, answers)["items"]
    return out


def _plan_row(r, quiz_row=None) -> dict:
    steps = json.loads(r["steps_json"])
    done = sum(1 for s in steps if s.get("completed"))
    total = len(steps) or 1
    progress = round(100 * done / total)
    return {
        "id": r["id"],
        "attempt_id": r["attempt_id"],
        "quiz_id": r["quiz_id"],
        "title": r["title"],
        "objective": r["objective"],
        "weak_topics": json.loads(r["weak_topics_json"]),
        "steps": steps,
        "progress": progress,
        "status": "completed" if steps and done == len(steps) else "active",
        "completion_criteria": r["completion_criteria"],
        "course_id": _row_get(quiz_row, "course_id") if quiz_row else None,
        "course": _course_for_row(quiz_row) if quiz_row else None,
        "generation_source": r["generation_source"],
        "generation_note": r["generation_note"],
        "created_at": r["created_at"],
    }


@router.get("/catalog")
def course_catalog(q: Optional[str] = None, category: Optional[str] = None):
    """Search the free-course catalog by free text and/or category."""
    items = search_courses(q=q, category=category)
    return {
        "total": len(items),
        "catalog_total": catalog_size(),
        "categories": categories(),
        "courses": items,
    }


@router.get("/presets")
def presets():
    return PRESETS


@router.post("/quiz/generate", status_code=201)
def create_quiz(body: QuizGenerateIn):
    doc_text = None
    source_type = "topic"
    subject = (body.topic or "").strip()
    course = get_course(body.course_id) if body.course_id else None
    if body.course_id and not course:
        raise HTTPException(404, "Free course not found in the catalog.")

    if body.document_id:
        with get_db() as db:
            doc = db.execute("SELECT * FROM documents WHERE id=?", (body.document_id,)).fetchone()
        if not doc:
            raise HTTPException(404, "Study document not found.")
        doc_text = doc["extracted_text"]
        source_type = "document"
        if not subject:
            subject = doc["filename"]

    focus_topics = [t.strip() for t in (body.focus_topics or []) if t.strip()]
    num_questions = body.num_questions
    if course:
        subject = course["title"]
        source_type = "course"
        if focus_topics:
            seen = {t.lower() for t in focus_topics}
            focus_topics += [t for t in course["topics"] if t.lower() not in seen]
        else:
            focus_topics = list(course["topics"])
        # Free-course diagnostics should always cover 8-10 topics/questions.
        num_questions = max(8, min(10, int(body.num_questions or 8)))

    if not subject:
        raise HTTPException(422, "Provide a course, topic, or select a study document.")

    quiz, source, note = generate_quiz(
        subject=subject,
        difficulty=body.difficulty,
        num_questions=num_questions,
        document_text=doc_text,
        focus_topics=focus_topics,
        course=course,
    )
    qid = new_id("quiz")
    q_dicts = [q.model_dump() for q in quiz.questions]
    with get_db() as db:
        db.execute(
            "INSERT INTO quizzes (id,title,subject,difficulty,source_doc_id,source_type,course_id,generation_source,generation_note,questions_json,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (qid, quiz.title, quiz.subject, body.difficulty, body.document_id, source_type, course["id"] if course else None, source, note, json.dumps(q_dicts), now()),
        )
        r = db.execute("SELECT * FROM quizzes WHERE id=?", (qid,)).fetchone()
    log_event("quiz_generated", f"Generated {len(q_dicts)}-question diagnostic for '{quiz.subject}' ({source})")
    return _quiz_row(r)


@router.get("/quizzes")
def list_quizzes():
    with get_db() as db:
        rows = db.execute("SELECT * FROM quizzes ORDER BY created_at DESC, rowid DESC").fetchall()
    return [_quiz_row(r) for r in rows]


@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: str):
    with get_db() as db:
        r = db.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Quiz not found.")
    return _quiz_row(r)


@router.post("/quiz/submit", status_code=201)
def submit_quiz(body: QuizSubmitIn):
    with get_db() as db:
        q = db.execute("SELECT * FROM quizzes WHERE id=?", (body.quiz_id,)).fetchone()
        if not q:
            raise HTTPException(404, "Quiz not found.")
        questions = json.loads(q["questions_json"])
        graded = grade_quiz(questions, body.answers)
        aid = new_id("att")
        db.execute(
            "INSERT INTO quiz_attempts (id,quiz_id,answers_json,overall_score,correct_count,total_count,topic_scores_json,weak_topics_json,diagnostic_summary,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (
                aid, q["id"], json.dumps(body.answers), graded["overall_score"],
                graded["correct_count"], graded["total_count"],
                json.dumps(graded["topic_scores"]), json.dumps(graded["weak_topics"]),
                graded["diagnostic_summary"], now(),
            ),
        )
        r = db.execute("SELECT * FROM quiz_attempts WHERE id=?", (aid,)).fetchone()
    weak_str = ", ".join(graded["weak_topics"]) if graded["weak_topics"] else "none"
    log_event("quiz_submitted", f"Scored {graded['overall_score']}% on '{q['subject']}' (weak: {weak_str})")
    return _attempt_row(r, q)


@router.get("/attempts")
def list_attempts():
    with get_db() as db:
        rows = db.execute("SELECT * FROM quiz_attempts ORDER BY created_at DESC, rowid DESC").fetchall()
        quizzes = {r["id"]: r for r in db.execute("SELECT * FROM quizzes").fetchall()}
    return [_attempt_row(r, quizzes.get(r["quiz_id"])) for r in rows]


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: str):
    with get_db() as db:
        r = db.execute("SELECT * FROM quiz_attempts WHERE id=?", (attempt_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Quiz attempt not found.")
        q = db.execute("SELECT * FROM quizzes WHERE id=?", (r["quiz_id"],)).fetchone()
    return _attempt_row(r, q)


@router.post("/study-plan/generate", status_code=201)
def create_study_plan(body: StudyPlanGenerateIn):
    with get_db() as db:
        if not body.regenerate:
            existing = db.execute("SELECT * FROM study_plans WHERE attempt_id=?", (body.attempt_id,)).fetchone()
            if existing:
                q_existing = db.execute("SELECT * FROM quizzes WHERE id=?", (existing["quiz_id"],)).fetchone()
                return _plan_row(existing, q_existing)
        att = db.execute("SELECT * FROM quiz_attempts WHERE id=?", (body.attempt_id,)).fetchone()
        if not att:
            raise HTTPException(404, "Quiz attempt not found.")
        q = db.execute("SELECT * FROM quizzes WHERE id=?", (att["quiz_id"],)).fetchone()
        if not q:
            raise HTTPException(404, "Source quiz not found.")

    questions = json.loads(q["questions_json"])
    answers = json.loads(att["answers_json"])
    graded = grade_quiz(questions, answers)
    missed = [it for it in graded["items"] if not it["is_correct"]]
    course = _course_for_row(q)

    plan, source, note = generate_study_plan(
        subject=q["subject"],
        overall_score=att["overall_score"],
        topic_scores=graded["topic_scores"],
        weak_topics=graded["weak_topics"],
        missed_items=missed,
        course=course,
    )
    pid = new_id("plan")
    steps_dicts = [s.model_dump() for s in plan.steps]
    with get_db() as db:
        if body.regenerate:
            db.execute("DELETE FROM study_plans WHERE attempt_id=?", (body.attempt_id,))
        db.execute(
            "INSERT INTO study_plans (id,attempt_id,quiz_id,title,objective,weak_topics_json,steps_json,completion_criteria,generation_source,generation_note,created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                pid, att["id"], q["id"], plan.title, plan.objective,
                json.dumps(graded["weak_topics"]), json.dumps(steps_dicts),
                plan.completion_criteria, source, note, now(),
            ),
        )
        r = db.execute("SELECT * FROM study_plans WHERE id=?", (pid,)).fetchone()
    log_event("study_plan_generated", f"Created {len(steps_dicts)}-step study plan for '{q['subject']}' ({source})")
    return _plan_row(r, q)


@router.get("/study-plans")
def list_study_plans():
    with get_db() as db:
        rows = db.execute("SELECT * FROM study_plans ORDER BY created_at DESC, rowid DESC").fetchall()
        quizzes = {r["id"]: r for r in db.execute("SELECT * FROM quizzes").fetchall()}
    return [_plan_row(r, quizzes.get(r["quiz_id"])) for r in rows]


@router.patch("/study-plans/{plan_id}/steps/{step_order}")
def toggle_step(plan_id: str, step_order: int, body: StudyStepPatchIn):
    with get_db() as db:
        r = db.execute("SELECT * FROM study_plans WHERE id=?", (plan_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Study plan not found.")
        steps = json.loads(r["steps_json"])
        target = next((s for s in steps if s["order"] == step_order), None)
        if not target:
            raise HTTPException(404, f"Step {step_order} not found.")
        target["completed"] = body.completed
        db.execute("UPDATE study_plans SET steps_json=? WHERE id=?", (json.dumps(steps), plan_id))
        updated = db.execute("SELECT * FROM study_plans WHERE id=?", (plan_id,)).fetchone()
        quiz = db.execute("SELECT * FROM quizzes WHERE id=?", (r["quiz_id"],)).fetchone()
    if body.completed:
        log_event("study_step_completed", f"Completed step {step_order}: '{target['title']}'")
    return _plan_row(updated, quiz)


@router.get("/study-plans/{plan_id}/calendar")
def export_study_calendar(plan_id: str):
    with get_db() as db:
        r = db.execute("SELECT * FROM study_plans WHERE id=?", (plan_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Study plan not found.")
    steps = json.loads(r["steps_json"])
    start = date.today() + timedelta(days=1)
    lines = [
        f"{(start + timedelta(days=i)).isoformat()} | Study Step {s['order']}: {s['title']} ({s['topic']}, {s['estimated_minutes']}m)"
        for i, s in enumerate(steps)
    ]
    data = build_ics("\n".join(lines), plan_id)
    return Response(
        data,
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="{plan_id}-study-plan.ics"'},
    )
