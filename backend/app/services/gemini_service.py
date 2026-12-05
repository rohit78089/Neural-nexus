"""AI provider abstraction. Gemini is the only provider; others can implement AIProvider."""
import httpx
from pydantic import ValidationError
from .. import config
from ..schemas import AnalysisResult
from ..utils.json_parser import parse_json_loose

PROMPT = """You are a careful document analyst. Analyze the document below and reply with ONE JSON object only.
Rules:
- Never invent dates, names, requirements or facts. Use only what the document states.
- If a deadline is ambiguous or relative (e.g. "next Friday", "end of month" with no reference date), set due_date to null and due_uncertain to true.
- Dates must be YYYY-MM-DD when known.
- Every task must include "evidence": a short exact quote from the document supporting it.
- importance is one of low, medium, high.
- "dependencies" lists titles of other tasks in your list that must happen first.
JSON shape:
{"title": str, "document_type": str (email|report|invoice|contract|notice|assignment|meeting_notes|other), "summary": str,
 "important_dates": [{"date": str, "label": str, "uncertain": bool}],
 "people_and_organizations": [str],
 "tasks": [{"title": str, "description": str, "due_date": str|null, "due_uncertain": bool, "importance": str, "evidence": str, "dependencies": [str], "suggested_next_action": str}],
 "required_deliverables": [str], "risks": [str], "missing_information": [str]}

DOCUMENT:
"""


class AIUnavailable(Exception):
    pass


class AIProvider:
    name = "base"

    def analyze(self, text: str) -> AnalysisResult:
        raise NotImplementedError


class GeminiProvider(AIProvider):
    name = "gemini"

    def analyze(self, text: str) -> AnalysisResult:
        key = config.gemini_key()
        if not key:
            raise AIUnavailable("GEMINI_API_KEY is not set.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.gemini_model()}:generateContent"
        body = {
            "contents": [{"parts": [{"text": PROMPT + text[: config.MAX_TEXT_CHARS]}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        }
        try:
            r = httpx.post(url, params={"key": key}, json=body, timeout=60)
        except httpx.HTTPError as e:
            raise AIUnavailable(f"Could not reach Gemini: {e.__class__.__name__}")
        if r.status_code == 404:
            raise AIUnavailable(f"Model '{config.gemini_model()}' is not available for this API key (404). Change GEMINI_MODEL in backend/.env (for example gemini-3.5-flash-lite) and restart the backend")
        if r.status_code != 200:
            try:
                msg = r.json()["error"]["message"]
            except Exception:
                msg = r.text[:200]
            raise AIUnavailable(f"Gemini returned {r.status_code}: {msg}")
        try:
            raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return AnalysisResult.model_validate(parse_json_loose(raw))
        except (KeyError, IndexError, ValueError, ValidationError) as e:
            raise AIUnavailable(f"Gemini reply was not valid structured JSON ({e.__class__.__name__}).")


def get_provider() -> AIProvider:
    return GeminiProvider()
