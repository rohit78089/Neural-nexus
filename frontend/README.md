# NEXUSFLOW AI — Personal Learning Coach

AI-Powered Personal Learning Coach built for **PS 01**: run a diagnostic quiz (from curated tracks, custom topics, or uploaded PDF/lecture notes), summarize topic-wise scores to identify weak topics, and generate a focused **3–5 step study plan** with live progress tracking and `.ics` schedule export.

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
- `backend/app`: `main.py`, `config.py`, `database.py`, `schemas.py`, `api/` (`coach`, `documents`, `system`), `services/` (`coach_service`, `document_service`, `export_service`, `gemini_service`), `utils/` (`json_parser`, `validation`)
- `frontend/src`: `App.tsx`, `api.ts`, `ctx.ts`, `types.ts`, `components/` (`Topbar`, `Sidebar`, `StatCard`, `PriorityBadge`, `TopicChart`, `DocumentUploader`), `pages/` (`Dashboard`, `DiagnosticQuiz`, `StudyPlan`, `Documents`, `ActivityLog`, `SettingsPage`)
