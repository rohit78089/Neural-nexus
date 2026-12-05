import os, tempfile
os.environ["NEXUSFLOW_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["GEMINI_API_KEY"] = ""
import fitz
from fastapi.testclient import TestClient
from app.main import app

EMAIL = """Subject: Project Alpha kickoff
From: Priya Sharma <priya@example.com>

Hi team,
Please submit the project proposal by 2026-12-20.
We must confirm the venue booking before the kickoff.
- Send the budget sheet to finance by December 18, 2026
- Prepare slides for the demo next Friday
Thanks!"""


def pdf_bytes(text):
    d = fitz.open(); p = d.new_page(); p.insert_text((72, 72), text); b = d.tobytes(); d.close(); return b


def test_all():
    with TestClient(app) as c:
        assert c.get("/api/health").json()["status"] == "ok"
        r = c.post("/api/documents/text", json={"text": EMAIL, "kind": "email"}); assert r.status_code == 201
        did = r.json()["id"]
        assert c.post("/api/documents/text", json={"text": "hi"}).status_code == 400
        assert c.post("/api/documents/upload", files={"file": ("a.txt", b"hello", "text/plain")}).status_code == 415
        assert c.post("/api/documents/upload", files={"file": ("a.pdf", b"not pdf", "application/pdf")}).status_code == 415
        blank = fitz.open(); blank.new_page(); sb = blank.tobytes()
        r = c.post("/api/documents/upload", files={"file": ("scan.pdf", sb, "application/pdf")}); assert r.status_code == 422 and "OCR" in r.json()["detail"]
        r = c.post("/api/documents/upload", files={"file": ("ok.pdf", pdf_bytes("Please submit the report by 2026-12-30 to the dean."), "application/pdf")}); assert r.status_code == 201
        r = c.post("/api/analyze", json={"document_id": did}); j = r.json()
        assert r.status_code == 200 and j["source"] == "fallback" and "NOT AI" in j["note"]
        titles = {t["title"]: t for t in j["tasks"]}
        assert len(j["tasks"]) >= 3, j["tasks"]
        prop = next(t for t in j["tasks"] if "proposal" in t["title"].lower()); assert prop["due_date"] == "2026-12-20" and prop["evidence"]
        fri = next(t for t in j["tasks"] if "slides" in t["title"].lower()); assert fri["due_date"] is None and fri["due_uncertain"]
        assert c.post("/api/analyze", json={"document_id": "nope"}).status_code == 404
        tid = prop["id"]
        assert c.patch(f"/api/tasks/{tid}", json={"status": "completed"}).json()["status"] == "completed"
        assert c.patch(f"/api/tasks/{tid}", json={"priority": "Bogus"}).status_code == 422
        assert c.patch(f"/api/tasks/{tid}", json={"title": "Edited"}).json()["title"] == "Edited"
        assert len(c.get("/api/tasks?status=pending&sort=deadline").json()) == len(j["tasks"]) - 1
        w = c.post("/api/workflows/generate", json={"document_id": did}); assert w.status_code == 201
        assert w.json()["progress"] == 0 and len(w.json()["steps"]) == len(j["tasks"]) - 1
        assert c.get("/api/workflows").json()
        for kind in ("email_draft", "checklist", "meeting_prep", "calendar", "followup"):
            a = c.post("/api/actions/generate", json={"action_type": kind, "document_id": did}); assert a.status_code == 201, (kind, a.text)
            if kind == "calendar":
                cal = c.get(f"/api/actions/calendar/{a.json()['id']}"); assert cal.status_code == 200 and b"VEVENT" in cal.content
        aid = a.json()["id"]
        assert "No email" in c.post("/api/actions/approve", json={"action_id": aid}).json()["note"]
        assert c.get("/api/stats").json()["completed"] == 1
        types = {e["event_type"] for e in c.get("/api/activity").json()}
        assert {"document_uploaded", "analysis", "tasks_extracted", "workflow_generated", "action_approved", "task_completed", "error"} <= types
        assert c.delete(f"/api/tasks/{tid}").status_code == 204
        assert c.delete(f"/api/documents/{did}").status_code == 204


def test_gemini_path_and_bad_json(monkeypatch):
    import json, httpx
    from app import config
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    good = {"title": "T", "document_type": "email", "summary": "S", "important_dates": [], "people_and_organizations": ["Acme"],
            "tasks": [{"title": "A", "description": "d", "due_date": "2026-12-25", "due_uncertain": False, "importance": "high", "evidence": "quote", "dependencies": [], "suggested_next_action": "go"},
                      {"title": "B", "description": "d", "due_date": None, "due_uncertain": True, "importance": "weird", "evidence": "q2", "dependencies": ["A"], "suggested_next_action": "x"}],
            "required_deliverables": [], "risks": ["r"], "missing_information": []}
    class R:
        status_code = 200
        def __init__(s, t): s.t = t
        def json(s): return {"candidates": [{"content": {"parts": [{"text": s.t}]}}]}
    reply = {"v": "```json\n" + json.dumps(good) + "\n```"}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: R(reply["v"]))
    with TestClient(app) as c:
        did = c.post("/api/documents/text", json={"text": "Some long enough document text here."}).json()["id"]
        j = c.post("/api/analyze", json={"document_id": did}).json()
        assert j["source"] == "gemini" and j["note"] == "" and len(j["tasks"]) == 2
        b = next(t for t in j["tasks"] if t["title"] == "B"); assert b["dependencies"] == ["A"]
        reply["v"] = "not json at all"
        j = c.post("/api/analyze", json={"document_id": did}).json()
        assert j["source"] == "fallback" and "NOT AI" in j["note"]


SAMPLE = "An investor has requested a company presentation, financial projections and a product demonstration before Friday. A meeting is expected next week."


def test_sample_flow_dedup_and_edits():
    from datetime import date
    with TestClient(app) as c:
        did = c.post("/api/documents/text", json={"text": SAMPLE, "title": "Sample"}).json()["id"]
        j = c.post("/api/analyze", json={"document_id": did}).json()
        assert j["source"] == "fallback"
        titles = [t["title"].lower() for t in j["tasks"]]
        assert len(titles) == 3 and any("presentation" in t for t in titles) and any("projections" in t for t in titles) and any("demonstration" in t for t in titles)
        for t in j["tasks"]:
            assert t["due_date"] is None and t["due_uncertain"] and t["inferred_label"] == "Friday"
            assert date.fromisoformat(t["inferred_date"]).weekday() == 4 and date.fromisoformat(t["inferred_date"]) > date.today()
            assert "inferred" in t["priority_reason"]
        # calendar blocked until a date is confirmed
        assert c.post("/api/actions/generate", json={"action_type": "calendar", "document_id": did}).status_code == 409
        # confirm one date, edit another title, complete the third
        a, b, d3 = j["tasks"]
        assert c.patch(f"/api/tasks/{a['id']}", json={"due_date": a["inferred_date"]}).json()["due_uncertain"] is False
        c.patch(f"/api/tasks/{b['id']}", json={"title": "My custom title"})
        c.patch(f"/api/tasks/{d3['id']}", json={"status": "completed"})
        cal = c.post("/api/actions/generate", json={"action_type": "calendar", "document_id": did})
        assert cal.status_code == 201 and c.get(f"/api/actions/calendar/{cal.json()['id']}").status_code == 200
        # reprocess: no duplicates, edits and completion preserved
        j2 = c.post("/api/analyze", json={"document_id": did}).json()
        assert len(j2["tasks"]) == 3
        byid = {t["id"]: t for t in j2["tasks"]}
        assert byid[a["id"]]["due_date"] == a["inferred_date"]
        assert byid[b["id"]]["title"] == "My custom title"
        assert byid[d3["id"]]["status"] == "completed"
        assert c.post("/api/workflows/generate", json={"document_id": did}).status_code == 201
        assert "Thank you" in c.post("/api/actions/generate", json={"action_type": "email_draft", "document_id": did}).json()["content"]


def test_ai_invalid_date_is_dropped():
    from app.schemas import ExtractedTask
    assert ExtractedTask(title="x", due_date="2026-13-45").due_date is None
    assert ExtractedTask(title="x", due_date="2026-12-05T10:00").due_date == "2026-12-05"


def test_gemini_404_message(monkeypatch):
    import httpx
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    class R:
        status_code = 404
        text = "no longer available"
        def json(self): return {"error": {"message": "x"}}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: R())
    with TestClient(app) as c:
        did = c.post("/api/documents/text", json={"text": "Please send the report by 2026-12-30."}).json()["id"]
        j = c.post("/api/analyze", json={"document_id": did}).json()
        assert j["source"] == "fallback" and "GEMINI_MODEL" in j["note"] and "NOT AI" in j["note"]
        assert len(j["tasks"]) >= 1
        assert c.get("/api/health").json()["model"] == "gemini-3.5-flash-lite"
