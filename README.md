# NEXUSFLOW AI — Personal Learning Coach

AI-Powered Personal Learning Coach built for **PS 01**: run a diagnostic quiz (from a large free-course catalog, any custom topic, or uploaded PDF/lecture notes), summarize topic-wise scores to identify weak topics, and generate a focused **3–5 step study plan** with free-course resource links, live progress tracking and `.ics` schedule export.

The catalog ships with **92 free courses across 10 categories** (Programming, Web Development, Data Science and AI/ML, Computer Science, Mathematics, Science, Business and Economics, Languages, Competitive Exams, Design), sourced from freeCodeCamp, Khan Academy, MIT OpenCourseWare, Harvard CS50, Coursera audit tracks, Kaggle Learn, Google/Microsoft Learn, W3Schools, NPTEL, Duolingo and more. Browse/search it in the app or via `GET /api/coach/catalog?q=python&category=Programming`.

## Run Manually (PowerShell)

**Terminal 1 (Backend):**
```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm.cmd run dev
```

Open http://localhost:5173/ (API docs: http://127.0.0.1:8000/docs).

## AI Configuration
Add your Gemini API key in `backend\.env`:
```env
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-3.5-flash-lite
```
Without a key (or on API errors), curated diagnostic banks and deterministic fallback study plans run automatically and are labeled `NOT AI`.

## Tests & Build
```powershell
cd backend ; .\venv\Scripts\python.exe -m pytest -q
cd frontend ; npm.cmd run build
```

## Project Structure
- `backend/app`: `main.py`, `config.py`, `database.py`, `schemas.py`, `api/` (`coach`, `documents`, `system`), `services/` (`coach_service`, `course_service`, `document_service`, `export_service`, `gemini_service`), `data/course_catalog.json`, `utils/` (`json_parser`, `validation`)
- `frontend/src`: `App.tsx`, `api.ts`, `ctx.ts`, `types.ts`, `components/` (`Topbar`, `Sidebar`, `StatCard`, `PriorityBadge`, `TopicChart`, `DocumentUploader`), `pages/` (`Dashboard`, `DiagnosticQuiz`, `StudyPlan`, `Documents`, `ActivityLog`, `SettingsPage`)
