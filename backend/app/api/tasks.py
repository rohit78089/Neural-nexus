import json
from fastapi import APIRouter, HTTPException
from ..database import get_db, log_event
from ..schemas import TaskPatch

router = APIRouter(prefix="/api/tasks", tags=["tasks"])
PRIORITIES = ("Critical", "High", "Medium", "Low")
STATUSES = ("pending", "completed")


def task_row(r) -> dict:
    return {
        "id": r["id"], "document_id": r["document_id"], "title": r["title"], "description": r["description"],
        "priority": r["priority"], "due_date": r["due_date"], "status": r["status"], "evidence": r["evidence"],
        "created_at": r["created_at"], "dependencies": json.loads(r["dependencies"] or "[]"),
        "next_action": r["next_action"], "inferred_date": r["inferred_date"], "inferred_label": r["inferred_label"], "user_edited": bool(r["user_edited"]), "priority_reason": r["priority_reason"], "due_uncertain": bool(r["due_uncertain"]),
    }


@router.get("")
def list_tasks(status: str = "", priority: str = "", document_id: str = "", sort: str = ""):
    q, args = "SELECT t.*, d.filename AS source_document FROM tasks t LEFT JOIN documents d ON d.id=t.document_id WHERE 1=1", []
    if status:
        q += " AND t.status=?"; args.append(status)
    if priority:
        q += " AND t.priority=?"; args.append(priority)
    if document_id:
        q += " AND t.document_id=?"; args.append(document_id)
    q += " ORDER BY (t.due_date IS NULL), t.due_date, t.created_at" if sort == "deadline" else " ORDER BY t.created_at DESC, t.rowid DESC"
    with get_db() as db:
        rows = db.execute(q, args).fetchall()
    return [{**task_row(r), "source_document": r["source_document"]} for r in rows]


@router.patch("/{task_id}")
def patch_task(task_id: str, body: TaskPatch):
    data = body.model_dump(exclude_none=True)
    if "priority" in data and data["priority"] not in PRIORITIES:
        raise HTTPException(422, f"priority must be one of {PRIORITIES}")
    if "status" in data and data["status"] not in STATUSES:
        raise HTTPException(422, f"status must be one of {STATUSES}")
    if "title" in data and not data["title"].strip():
        raise HTTPException(422, "title cannot be empty")
    if "due_date" in data:
        if data["due_date"] == "":
            data["due_date"] = None
        else:
            from datetime import datetime
            try:
                datetime.strptime(data["due_date"], "%Y-%m-%d")
            except ValueError:
                raise HTTPException(422, "due_date must be YYYY-MM-DD")
        data["due_uncertain"] = 0
    if "next_action" not in data and False:
        pass
    with get_db() as db:
        r = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Task not found.")
        if data and set(data) != {"status"}:
            data["user_edited"] = 1
        if data:
            sets = ", ".join(f"{k}=?" for k in data)
            db.execute(f"UPDATE tasks SET {sets} WHERE id=?", [*data.values(), task_id])
        r = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if data.get("status") == "completed":
        log_event("task_completed", f"Completed '{r['title']}'")
    elif data:
        log_event("task_updated", f"Edited '{r['title']}' ({', '.join(data)})")
    return task_row(r)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: str):
    with get_db() as db:
        r = db.execute("SELECT title FROM tasks WHERE id=?", (task_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Task not found.")
        db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    log_event("task_deleted", f"Deleted '{r['title']}'")
