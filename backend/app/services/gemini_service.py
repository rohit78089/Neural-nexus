"""Gemini JSON client shared by Learning Coach services."""
import httpx
from .. import config
from ..utils.json_parser import parse_json_loose


class AIUnavailable(Exception):
    pass


def call_gemini_json(prompt: str) -> dict:
    """Call Gemini REST API expecting a single JSON object; raise AIUnavailable on failure."""
    key = config.gemini_key()
    if not key:
        raise AIUnavailable("GEMINI_API_KEY is not set.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{config.gemini_model()}:generateContent"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
    }
    try:
        r = httpx.post(url, params={"key": key}, json=body, timeout=60)
    except httpx.HTTPError as e:
        raise AIUnavailable(f"Could not reach Gemini: {e.__class__.__name__}")
    if r.status_code == 404:
        raise AIUnavailable(f"Model '{config.gemini_model()}' is not available (404).")
    if r.status_code != 200:
        try:
            msg = r.json()["error"]["message"]
        except Exception:
            msg = r.text[:200]
        raise AIUnavailable(f"Gemini returned {r.status_code}: {msg}")
    try:
        raw = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        return parse_json_loose(raw)
    except (KeyError, IndexError, ValueError) as e:
        raise AIUnavailable(f"Gemini reply was not valid JSON ({e.__class__.__name__}).")
