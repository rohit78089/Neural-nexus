import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from ..database import get_db, new_id, now, log_event
from ..schemas import ActionIn, ActionApproveIn, ActionPatch
from ..services.export_service import build_ics

router = APIRouter(prefix="/api/actions", tags=["actions"])
TYPES = {"email_draft": "Email draft", "checklist": "Checklist", "meeting_prep": "Meeting prep plan",
         "calendar": "Calendar reminders", "followup": "Follow-up message"}


def _scope(db, body: ActionIn):
    ctx = {"doc": None, "tasks": []}
    if body.workflow_id:
        w = db.execute("SELECT * FROM workflows WHERE id=?", (body.workflow_id,)).fetchone()
        if not w:
            raise HTTPException(404, "Workflow not found.")
        ids = [s["task_id"] for s in json.loads(w["steps_json"])]
        if ids:
            q = ",".join("?" * len(ids))
            rows = {r["id"]: r for r in db.execute(f"SELECT * FROM tasks WHERE id IN ({q})", ids)}
            ctx["tasks"] = [rows[i] for i in ids if i in rows]
        ctx["name"] = w["title"]
    elif body.document_id:
        d = db.execute("SELECT * FROM documents WHERE id=?", (body.document_id,)).fetchone()
        if not d:
            raise HTTPException(404, "Document not found.")
        ctx["doc"] = d
        ctx["tasks"] = db.execute("SELECT * FROM tasks WHERE document_id=? ORDER BY (due_date IS NULL), due_date", (d["id"],)).fetchall()
        ctx["name"] = d["filename"]
    else:
        ctx["tasks"] = db.execute("SELECT * FROM tasks ORDER BY (due_date IS NULL), due_date").fetchall()
        ctx["name"] = "all tasks"
    return ctx


def _due(t):
    if t["due_date"]:
        return f" (due {t['due_date']})"
    return " (deadline unclear, please confirm)" if t["due_uncertain"] else ""


def generate_content(kind: str, ctx) -> str:
    tasks = [t for t in ctx["tasks"] if t["status"] != "completed"]
    name = ctx["name"]
    if kind == "checklist":
        return f"Checklist: {name}\n\n" + "\n".join(f"- [ ] {t['title']}{_due(t)}" for t in tasks)
    if kind == "calendar":
        return "\n".join(f"{t['due_date']} | {t['title']}" for t in tasks if t["due_date"]) or ""
    if kind == "email_draft":
        return ("Subject: Next steps: " + name + "\n\nHi [Recipient name],\n\nThank you for your request (" + name +
                "). Here is what I will prepare:\n\n" + "\n".join(f"- {t['title']}{_due(t)}" for t in tasks) +
                "\n\nPlease tell me if anything is missing or if any date is wrong.\n\nThanks,\n[Your name]")
    if kind == "followup":
        return ("Hi [Recipient name], a quick follow-up on " + name + ". Items still open on my side:\n" +
                "\n".join(f"- {t['title']}{_due(t)}" for t in tasks) + "\nCan you confirm the details above? Thanks, [Your name]")
    risks, missing = [], []
    if ctx["doc"] is not None and ctx["doc"]["analysis_json"]:
        a = json.loads(ctx["doc"]["analysis_json"])
        risks, missing = a.get("risks", []), a.get("missing_information", [])
    out = f"Meeting preparation: {name}\n\nAgenda\n" + "\n".join(f"{i}. {t['title']}{_due(t)}" for i, t in enumerate(tasks, 1))
    out += "\n\nQuestions to raise\n" + ("\n".join(f"- {m}" for m in missing) or "- (none identified)")
    out += "\n\nRisks to discuss\n" + ("\n".join(f"- {r}" for r in risks) or "- (none identified)")
    return out


@router.post("/generate", status_code=201)
def generate(body: ActionIn):
    if body.action_type not in TYPES:
        raise HTTPException(422, f"action_type must be one of {list(TYPES)}")
    with get_db() as db:
        ctx = _scope(db, body)
        if not [t for t in ctx["tasks"] if t["status"] != "completed"]:
            raise HTTPException(409, "No open tasks to generate from.")
        content = generate_content(body.action_type, ctx)
        if body.action_type == "calendar" and not content:
            raise HTTPException(409, "None of the open tasks have a confirmed due date, so there is nothing to put in a calendar.")
        aid = new_id("act")
        db.execute("INSERT INTO actions (id,workflow_id,action_type,content,approval_status,created_at,title) VALUES (?,?,?,?,?,?,?)",
                   (aid, body.workflow_id, body.action_type, content, "pending", now(), f"{TYPES[body.action_type]}: {ctx['name']}"))
        r = db.execute("SELECT * FROM actions WHERE id=?", (aid,)).fetchone()
    log_event("action_generated", f"Generated {TYPES[body.action_type]} for {ctx['name']}")
    return dict(r)


@router.get("")
def list_actions():
    with get_db() as db:
        return [dict(r) for r in db.execute("SELECT * FROM actions ORDER BY created_at DESC, rowid DESC")]


@router.patch("/{action_id}")
def edit(action_id: str, body: ActionPatch):
    with get_db() as db:
        if not db.execute("SELECT 1 FROM actions WHERE id=?", (action_id,)).fetchone():
            raise HTTPException(404, "Action not found.")
        db.execute("UPDATE actions SET content=? WHERE id=?", (body.content, action_id))
        r = db.execute("SELECT * FROM actions WHERE id=?", (action_id,)).fetchone()
    return dict(r)


@router.post("/approve")
def approve(body: ActionApproveIn):
    with get_db() as db:
        r = db.execute("SELECT * FROM actions WHERE id=?", (body.action_id,)).fetchone()
        if not r:
            raise HTTPException(404, "Action not found.")
        db.execute("UPDATE actions SET approval_status='approved' WHERE id=?", (body.action_id,))
        r = db.execute("SELECT * FROM actions WHERE id=?", (body.action_id,)).fetchone()
    log_event("action_approved", f"Approved {r['title']} (nothing was sent: no integration connected)")
    return {**dict(r), "note": "Marked approved. No email or external action was performed because no integration is connected."}


@router.get("/calendar/{action_id}")
def calendar(action_id: str):
    with get_db() as db:
        r = db.execute("SELECT * FROM actions WHERE id=?", (action_id,)).fetchone()
    if not r:
        raise HTTPException(404, "Action not found.")
    if r["action_type"] != "calendar":
        raise HTTPException(400, "This action is not a calendar export.")
    data = build_ics(r["content"], r["id"])
    if b"BEGIN:VEVENT" not in data:
        raise HTTPException(409, "No valid 'YYYY-MM-DD | title' lines to export.")
    return Response(data, media_type="text/calendar", headers={"Content-Disposition": f'attachment; filename="{action_id}.ics"'})
