import json
import os
import tempfile

os.environ["NEXUSFLOW_DB"] = os.path.join(tempfile.mkdtemp(), "coach_test.db")
os.environ["GEMINI_API_KEY"] = ""

import fitz
from fastapi.testclient import TestClient
from app.main import app
from app.services.coach_service import CURATED_BANKS


def _pdf_bytes(text: str) -> bytes:
    d = fitz.open()
    p = d.new_page()
    p.insert_text((72, 72), text)
    b = d.tobytes()
    d.close()
    return b


def test_coach_end_to_end_fallback_flow():
    with TestClient(app) as c:
        presets = c.get("/api/coach/presets")
        assert presets.status_code == 200 and len(presets.json()) >= 4

        # 1. Generate diagnostic quiz on Python & Data Structures (fallback mode)
        q_res = c.post(
            "/api/coach/quiz/generate",
            json={"topic": "Python & Data Structures", "difficulty": "intermediate", "num_questions": 8},
        )
        assert q_res.status_code == 201
        quiz = q_res.json()
        assert quiz["generation_source"] == "fallback"
        assert "NOT AI" in quiz["generation_note"]
        assert len(quiz["questions"]) == 8
        # Ensure answers are not leaked before submission
        for q in quiz["questions"]:
            assert "correct_index" not in q
            assert "explanation" not in q

        # 2. Answer Arrays (100% Strong), Trees (50% Medium), DP & Graphs (0% Weak)
        bank = CURATED_BANKS["python-dsa"]
        answers = {}
        seen_trees = False
        for i, q in enumerate(quiz["questions"]):
            truth = bank[i]["correct_index"]
            if q["topic"] in ("Dynamic Programming", "Graphs & BFS/DFS"):
                answers[q["id"]] = (truth + 1) % 4
            elif q["topic"] == "Recursion & Trees":
                if not seen_trees:
                    answers[q["id"]] = truth
                    seen_trees = True
                else:
                    answers[q["id"]] = (truth + 1) % 4
            else:
                answers[q["id"]] = truth

        sub = c.post("/api/coach/quiz/submit", json={"quiz_id": quiz["id"], "answers": answers})
        assert sub.status_code == 201
        att = sub.json()
        assert att["overall_score"] == 38
        assert att["risk_level"] == "High Risk"
        assert att["risk_score"] == 62
        assert set(att["weak_topics"]) == {"Dynamic Programming", "Graphs & BFS/DFS", "Recursion & Trees"}
        by_topic = {t["topic"]: t for t in att["topic_scores"]}
        assert by_topic["Arrays & Hashing"]["status"] == "Strong"
        assert by_topic["Arrays & Hashing"]["risk_level"] == "Low Risk"
        assert by_topic["Recursion & Trees"]["status"] == "Medium"
        assert by_topic["Recursion & Trees"]["risk_level"] == "Medium Risk"
        assert by_topic["Dynamic Programming"]["status"] == "Weak"
        assert by_topic["Dynamic Programming"]["risk_level"] == "High Risk"
        assert len(att["items"]) == 8

        # 3. Generate focused 3-5 step study plan
        sp_res = c.post("/api/coach/study-plan/generate", json={"attempt_id": att["id"]})
        assert sp_res.status_code == 201
        plan = sp_res.json()
        assert 3 <= len(plan["steps"]) <= 5
        assert plan["progress"] == 0
        assert set(plan["weak_topics"]) == {"Dynamic Programming", "Graphs & BFS/DFS", "Recursion & Trees"}
        assert plan["steps"][0]["priority"] == "Critical"
        assert any(s["priority"] == "Medium" for s in plan["steps"])

        # 4. Toggle step 1 complete -> verify progress & completion
        p2 = c.patch(f"/api/coach/study-plans/{plan['id']}/steps/1", json={"completed": True})
        assert p2.status_code == 200
        assert p2.json()["progress"] == round(100 / len(plan["steps"]))

        # 5. Export study plan calendar (.ics)
        cal = c.get(f"/api/coach/study-plans/{plan['id']}/calendar")
        assert cal.status_code == 200 and b"BEGIN:VEVENT" in cal.content

        # 6. Targeted re-quiz on weak topics
        rq = c.post(
            "/api/coach/quiz/generate",
            json={"topic": "Python & Data Structures", "focus_topics": att["weak_topics"], "num_questions": 4},
        )
        assert rq.status_code == 201
        assert all(q["topic"] in att["weak_topics"] for q in rq.json()["questions"])

        # 7. Stats reflect coach activity
        st = c.get("/api/stats").json()
        assert st["coach"]["quizzes_taken"] >= 1
        assert st["coach"]["weak_topics_count"] == 3
        assert st["coach"]["risk_level"] == "High Risk"
        assert st["coach"]["active_plan_progress"] > 0


def test_coach_quiz_from_study_document():
    notes = (
        "Gradient descent updates parameters in the opposite direction of the loss gradient.\n"
        "Learning rate controls the step size during optimization.\n"
        "Regularization penalizes large weights to reduce overfitting on training datasets.\n"
        "Cross-validation splits data into folds to estimate generalization performance reliably."
    )
    with TestClient(app) as c:
        assert c.get("/api/health").json()["status"] == "ok"
        assert c.post("/api/documents/upload", files={"file": ("bad.txt", b"hi", "text/plain")}).status_code == 415
        pdf = c.post(
            "/api/documents/upload",
            files={"file": ("ml_notes.pdf", _pdf_bytes(notes), "application/pdf")},
        )
        assert pdf.status_code == 201
        doc_id = pdf.json()["id"]
        q = c.post("/api/coach/quiz/generate", json={"document_id": doc_id, "num_questions": 4})
        assert q.status_code == 201
        data = q.json()
        assert data["source_type"] == "document"
        assert len(data["questions"]) >= 3
        assert c.delete(f"/api/documents/{doc_id}").status_code == 204
        assert len(c.get("/api/activity").json()) >= 2


def test_coach_gemini_path_and_fallback(monkeypatch):
    import httpx

    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    gemini_quiz = {
        "title": "Diagnostic: SQL Joins",
        "subject": "SQL Joins",
        "questions": [
            {
                "topic": "Inner Join",
                "difficulty": "intermediate",
                "question": "Which rows does INNER JOIN return?",
                "options": ["Only matching rows", "All left rows", "All right rows", "Cartesian product"],
                "correct_index": 0,
                "explanation": "INNER JOIN keeps only rows matching the join predicate in both tables.",
            },
            {
                "topic": "Left Join",
                "difficulty": "intermediate",
                "question": "What fills unmatched right-table columns in a LEFT JOIN?",
                "options": ["Zeros", "Empty strings", "NULL", "Errors"],
                "correct_index": 2,
                "explanation": "Unmatched right-side columns evaluate to NULL.",
            },
            {
                "topic": "Self Join",
                "difficulty": "intermediate",
                "question": "When is a self join useful?",
                "options": ["Hierarchical parent-child rows in one table", "Dropping tables", "Creating indexes", "Backing up logs"],
                "correct_index": 0,
                "explanation": "Self joins link rows within the same table, e.g. employee -> manager.",
            },
            {
                "topic": "Cross Join",
                "difficulty": "beginner",
                "question": "What does CROSS JOIN produce?",
                "options": ["Intersection", "Cartesian product", "Union", "Difference"],
                "correct_index": 1,
                "explanation": "CROSS JOIN pairs every row of table A with every row of table B.",
            },
        ],
    }
    gemini_plan = {
        "title": "Study Plan: SQL Joins",
        "objective": "Master Left Join NULL semantics and Self Joins.",
        "completion_criteria": "Score >=80% on SQL Joins re-quiz.",
        "steps": [
            {"order": 1, "topic": "Left Join", "title": "Trace LEFT JOIN NULL behavior", "objective": "Understand unmatched rows", "action": "Write 3 LEFT JOIN queries with WHERE right.id IS NULL.", "practice_prompt": "Find customers with zero orders.", "estimated_minutes": 25, "priority": "Critical"},
            {"order": 2, "topic": "Self Join", "title": "Practice hierarchical self joins", "objective": "Alias same table cleanly", "action": "Query an employees(id, manager_id) table.", "practice_prompt": "List each employee alongside manager name.", "estimated_minutes": 30, "priority": "High"},
            {"order": 3, "topic": "SQL Joins", "title": "Verify with targeted re-quiz", "objective": "Confirm >=80% mastery", "action": "Take the weak-topics re-quiz.", "practice_prompt": "Explain LEFT vs INNER JOIN in 2 sentences.", "estimated_minutes": 20, "priority": "Medium"},
        ],
    }

    class FakeResp:
        status_code = 200

        def __init__(self, payload):
            self.payload = payload

        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": json.dumps(self.payload)}]}}]}

    current = {"body": gemini_quiz}
    monkeypatch.setattr(httpx, "post", lambda *a, **k: FakeResp(current["body"]))

    with TestClient(app) as c:
        q = c.post("/api/coach/quiz/generate", json={"topic": "SQL Joins", "num_questions": 4}).json()
        assert q["generation_source"] == "gemini" and q["generation_note"] == ""
        att = c.post("/api/coach/quiz/submit", json={"quiz_id": q["id"], "answers": {"q1": 0, "q2": 0, "q3": 1, "q4": 1}}).json()
        assert set(att["weak_topics"]) == {"Left Join", "Self Join"}

        current["body"] = gemini_plan
        plan = c.post("/api/coach/study-plan/generate", json={"attempt_id": att["id"]}).json()
        assert plan["generation_source"] == "gemini"
        assert len(plan["steps"]) == 3


def test_course_catalog_and_course_quiz_flow():
    with TestClient(app) as c:
        cat = c.get("/api/coach/catalog")
        assert cat.status_code == 200
        data = cat.json()
        assert data["catalog_total"] >= 60
        assert len(data["categories"]) == 10
        assert len(data["courses"]) >= 60
        assert all(course["source_url"].startswith("http") for course in data["courses"])
        assert all(4 <= len(course["topics"]) <= 6 for course in data["courses"])

        search = c.get("/api/coach/catalog", params={"q": "python"}).json()
        assert search["total"] >= 1
        design = c.get("/api/coach/catalog", params={"category": "Design"}).json()
        assert design["total"] >= 5
        assert all(course["category"] == "Design" for course in design["courses"])

        course = next(x for x in data["courses"] if x["id"] == "kaggle-intro-ml")
        quiz = c.post(
            "/api/coach/quiz/generate",
            json={"course_id": course["id"], "num_questions": 8},
        ).json()
        assert quiz["generation_source"] == "fallback"
        assert quiz["course"]["id"] == course["id"]
        assert len(quiz["questions"]) >= 8
        assert {q["topic"] for q in quiz["questions"]} <= set(course["topics"])

        answers = {q["id"]: (0 if i < 3 else i % 4) for i, q in enumerate(quiz["questions"])}
        att = c.post("/api/coach/quiz/submit", json={"quiz_id": quiz["id"], "answers": answers}).json()
        assert att["course"]["id"] == course["id"]
        assert att["weak_topics"]

        plan = c.post("/api/coach/study-plan/generate", json={"attempt_id": att["id"]}).json()
        assert 3 <= len(plan["steps"]) <= 5
        assert plan["course"]["id"] == course["id"]
        assert all(step["resource_url"] == course["source_url"] for step in plan["steps"])
        assert all(step["resource_source"] == course["source"] for step in plan["steps"])
