# NEXUSFLOW AI
From Information Chaos to Action. Upload PDFs or paste emails, get tasks, deadlines, workflows, drafts and calendar files. Runs locally, costs nothing.

## Run it (Windows)
1. Double-click `start-backend.bat` (leave the window open).
2. Double-click `start-frontend.bat` (a second window; the browser opens at http://localhost:5173).
3. Add your free Gemini key: open `backend\.env` in Notepad, write `GEMINI_API_KEY=your_key` (get one at https://aistudio.google.com/apikey), save, then close and restart the backend window.

Without a key the app still works in rule-based fallback mode. Fallback results are always labeled "NOT AI".

## Manual commands
Backend:  cd backend ; venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
Frontend: cd frontend ; npm.cmd run dev
Tests:    cd backend ; venv\Scripts\python.exe -m pytest -q

## Structure
backend/app: main.py, config.py, database.py, schemas.py, api/ (documents, analysis, tasks, workflows, actions, system), services/ (gemini, document, extraction, priority, workflow, export), utils/ (validation, json_parser)
frontend/src: App.tsx, api.ts, components/, pages/

## Endpoints
POST /api/documents/upload, POST /api/documents/text, GET /api/documents, DELETE /api/documents/{id}
POST /api/analyze, GET /api/tasks, PATCH /api/tasks/{id}, DELETE /api/tasks/{id}
POST /api/workflows/generate, GET /api/workflows
POST /api/actions/generate, POST /api/actions/approve, GET /api/actions/calendar/{id} (ICS)
GET /api/activity, GET /api/stats, GET /api/health
Docs: http://localhost:8000/docs

## How it works
- PDF text via PyMuPDF. Scanned PDFs are rejected with a clear message (no OCR in the MVP).
- Gemini returns strict JSON validated by Pydantic. If Gemini fails (no key, quota, bad JSON), a deterministic rule-based extractor runs and the UI says so.
- Vague dates ("next Friday", "March 5" without a year) are never guessed: the task is flagged "Deadline unclear".
- Priority is rule-based and explainable: urgency (0-4) + importance (0-2) + dependents (0-2). Score 6+ Critical, 4-5 High, 2-3 Medium, else Low. Each task shows its score breakdown under Details.
- Action Center only generates text and ICS files. "Approve" records approval; nothing is ever sent because no email integration exists.

## Demo script (2 minutes)
1. Documents > Paste email > paste a messy email with deadlines > Add document (auto-analyzes).
2. Open Insights to show the extraction, then My Tasks to show evidence, priority reason and the "Deadline unclear" flag.
3. Workflow button on the document for the timeline; complete a task and watch progress move.
4. Action Center: email draft, checklist, calendar > Download .ics.
5. Activity Log shows every step.

## Sample demo
Documents > "Try the sample investor request". It runs through the normal pipeline (add, analyze). It extracts 3 deliverables, marks "Friday" as inferred (not a stated date), and shows a suggested date for you to confirm in My Tasks. Calendar reminders and .ics export only include tasks whose date you confirmed. Then use Workflow on the document, and Action Center for the response email and checklist.

## Reprocessing
Re-analyzing a document never duplicates tasks. Tasks you edited, re-prioritized, confirmed a date on, or completed are kept as they are.

## Notes
- Pick another model with GEMINI_MODEL in backend\.env if the default gemini-3.5-flash-lite is not available for your key.
- Data lives in backend\nexusflow.db (delete the file to reset).
