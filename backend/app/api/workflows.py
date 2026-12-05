import json
from fastapi import APIRouter, HTTPException
from ..database import get_db, new_id, now, log_event
from ..schemas import WorkflowIn
from ..services.workflow_service import build_steps

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


def workflow_out(r, db) -> dict:
    steps = json.loads(r["steps_json"])
    ids = [s["task_id"] for s in steps]
    status = {}
    if ids:
        q = ",".join("?" * len(ids))
        status = {t["id"]: t["status"] for t in db.execute(f"SELECT id,status FROM tasks WHERE id IN ({q})", ids)}
    for s in steps:
        s["status"] = status.get(s["task_id"], "removed")
    live = [s for s in steps if s["status"] != "removed"]
    done = sum(1 for s in live if s["status"] == "completed")
    progress = round(100 * done / len(live)) if live else 0
    return {"id": r["id"], "title": r["title"], "objective": r["objective"], "steps": steps, "progress": progress,
            "completion_criteria": r["completion_criteria"], "status": "completed" if live and done == len(live) else r["status"],
            "created_at": r["created_at"]}


@router.post("/generate", status_code=201)
def generate(body: WorkflowIn):
    with get_db() as db:
        if body.document_id:
            d = db.execute("SELECT * FROM documents WHERE id=?", (body.document_id,)).fetchone()
            if not d:
                raise HTTPException(404, "Document not found.")
            rows = db.execute("SELECT * FROM tasks WHERE document_id=? AND status='pending'", (d["id"],)).fetchall()
            title = f"Plan: {d['filename']}"
        else:
            rows = db.execute("SELECT * FROM tasks WHERE status='pending'").fetchall()
            title = "Plan: all pending tasks"
        if not rows:
            raise HTTPException(409, "No pending tasks to build a workflow from. Analyze a document first.")
        tasks = [dict(r) for r in rows]
        steps = build_steps(tasks)
        wid = new_id("wf")
        objective = f"Complete {len(steps)} task(s) in dependency order, earliest deadlines first."
        criteria = "All steps are marked complete and every deliverable has been reviewed."
        db.execute("INSERT INTO workflows (id,title,objective,steps_json,status,created_at,completion_criteria) VALUES (?,?,?,?,?,?,?)",
                   (wid, title, objective, json.dumps(steps), "active", now(), criteria))
        r = db.execute("SELECT * FROM workflows WHERE id=?", (wid,)).fetchone()
        out = workflow_out(r, db)
    log_event("workflow_generated", f"Generated '{title}' with {len(steps)} step(s)")
    return out


@router.get("")
def list_workflows():
    with get_db() as db:
        rows = db.execute("SELECT * FROM workflows ORDER BY created_at DESC, rowid DESC").fetchall()
        return [workflow_out(r, db) for r in rows]
