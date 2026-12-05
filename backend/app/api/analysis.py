import json
from fastapi import APIRouter, HTTPException
from ..database import get_db, new_id, now, log_event
from ..schemas import AnalyzeIn
from ..services.extraction_service import analyze_text, suggest_weekday_date
from ..services.priority_service import score_priority
from .documents import doc_row
from .tasks import task_row

import re


def norm_key(title: str, evidence: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", f"{title} | {evidence}".lower()).strip()


router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze")
def analyze(body: AnalyzeIn):
    with get_db() as db:
        d = db.execute("SELECT * FROM documents WHERE id=?", (body.document_id,)).fetchone()
    if not d:
        raise HTTPException(404, "Document not found.")
    result, source, note = analyze_text(d["extracted_text"], d["filename"])
    titles = [t.title.strip().lower() for t in result.tasks]
    with get_db() as db:
        existing = {r["norm_key"]: r for r in db.execute("SELECT * FROM tasks WHERE document_id=?", (d["id"],)).fetchall()}
        kept, seen = set(), set()
        added = 0
        for t in result.tasks:
            key = norm_key(t.title, t.evidence)
            if key in seen:
                continue
            seen.add(key)
            inferred, label = (None, "")
            if not t.due_date:
                inferred, label = suggest_weekday_date(f"{t.evidence} {t.title}")
                if inferred:
                    t.due_uncertain = True
            dependents = sum(1 for o in result.tasks if t.title.strip().lower() in [x.strip().lower() for x in o.dependencies])
            prio, why = score_priority(t.due_date or inferred, t.importance, dependents)
            if not t.due_date and inferred:
                why += f" (using inferred date {inferred}, not yet confirmed)"
            deps = json.dumps([x for x in t.dependencies if x.strip().lower() in titles])
            old = existing.get(key)
            if old:
                kept.add(key)
                if not old["user_edited"] and old["status"] != "completed":
                    db.execute("UPDATE tasks SET title=?,description=?,priority=?,due_date=?,evidence=?,dependencies=?,next_action=?,priority_reason=?,due_uncertain=?,inferred_date=?,inferred_label=? WHERE id=?",
                               (t.title, t.description, prio, t.due_date, t.evidence, deps, t.suggested_next_action, why, int(t.due_uncertain), inferred, label, old["id"]))
                continue
            added += 1
            db.execute(
                "INSERT INTO tasks (id,document_id,title,description,priority,due_date,status,evidence,created_at,dependencies,next_action,priority_reason,due_uncertain,inferred_date,inferred_label,user_edited,norm_key) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?)",
                (new_id("task"), d["id"], t.title, t.description, prio, t.due_date, "pending", t.evidence, now(), deps,
                 t.suggested_next_action, why, int(t.due_uncertain), inferred, label, key))
        for key, old in existing.items():
            if key not in kept and not old["user_edited"] and old["status"] != "completed":
                db.execute("DELETE FROM tasks WHERE id=?", (old["id"],))
        db.execute("UPDATE documents SET summary=?, document_type=?, analysis_json=?, analysis_source=?, analysis_note=? WHERE id=?",
                   (result.summary, result.document_type, result.model_dump_json(), source, note, d["id"]))
        doc = db.execute("SELECT * FROM documents WHERE id=?", (d["id"],)).fetchone()
        tasks = db.execute("SELECT * FROM tasks WHERE document_id=?", (d["id"],)).fetchall()
    log_event("analysis", f"Analyzed '{d['filename']}' via {source}")
    log_event("tasks_extracted", f"{added} new task(s), {len(tasks)} total for '{d['filename']}' ({source})")
    if source == "fallback":
        log_event("error", note)
    return {"source": source, "note": note, "document": doc_row(doc), "tasks": [task_row(t) for t in tasks]}
