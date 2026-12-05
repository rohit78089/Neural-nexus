"""Orchestrates analysis: Gemini first, deterministic fallback otherwise (always labeled)."""
import re
from datetime import date, datetime, timedelta
from typing import List, Optional, Tuple
from ..schemas import AnalysisResult, ExtractedTask, ImportantDate
from .gemini_service import get_provider, AIUnavailable

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"], 1)}
MON_RE = "|".join(list(MONTHS) + [m[:3] for m in MONTHS])
ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
MDY = re.compile(rf"\b({MON_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(\d{{4}})\b", re.I)
DMY = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({MON_RE})\.?,?\s+(\d{{4}})\b", re.I)
MD = re.compile(rf"\b({MON_RE})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!,?\s*\d{{4}})", re.I)
DM = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({MON_RE})\b(?!\.?,?\s*\d{{4}})", re.I)
RELATIVE = re.compile(r"\b(today|tomorrow|tonight|next (?:week|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)|end of (?:the )?(?:week|month|day)|eod|asap|this (?:week|friday|monday))\b", re.I)
ACTION = re.compile(r"\b(must|should|need(?:s)? to|required|require|please|submit|send|prepare|complete|review|schedule|confirm|deliver|register|pay|upload|finish|ensure|remember|reply|respond|book|call|sign|fill|attend|bring|share|update|follow up)\b", re.I)
BULLET = re.compile(r"^\s*(?:[-*\u2022]|\d+[.)]|\[ \])\s+")
URGENT = re.compile(r"\b(urgent|asap|immediately|critical|mandatory|final|last date|deadline)\b", re.I)


def _mon(s: str) -> int:
    s = s.lower()
    for k, v in MONTHS.items():
        if k.startswith(s[:3]):
            return v
    return 0


def find_dates(s: str) -> Tuple[Optional[str], bool]:
    """Return (iso_date or None, uncertain). Partial / relative dates are never guessed."""
    m = ISO.search(s)
    if m:
        try:
            return datetime(int(m[1]), int(m[2]), int(m[3])).date().isoformat(), False
        except ValueError:
            return None, True
    m = MDY.search(s)
    if m:
        try:
            return datetime(int(m[3]), _mon(m[1]), int(m[2])).date().isoformat(), False
        except ValueError:
            return None, True
    m = DMY.search(s)
    if m:
        try:
            return datetime(int(m[3]), _mon(m[2]), int(m[1])).date().isoformat(), False
        except ValueError:
            return None, True
    if MD.search(s) or DM.search(s) or RELATIVE.search(s):
        return None, True
    return None, False


WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
WD_RE = re.compile(r"\b(?:before|by|on|until|prior to|this|next)?\s*(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", re.I)
LIST_RE = re.compile(r"\b(?:requested|requests|requesting|requires|needs|wants|asked for|expects|expecting)\s+(.+?)(?:\s+(?:before|by|on|until|prior to)\b|[.;]|$)", re.I)


def suggest_weekday_date(s: str, today: Optional[date] = None) -> Tuple[Optional[str], str]:
    """If the text names a weekday (e.g. 'before Friday'), suggest the next such date. Never confirmed."""
    m = WD_RE.search(s)
    if not m:
        return None, ""
    today = today or date.today()
    wd = WEEKDAYS.index(m.group(1).lower())
    ahead = (wd - today.weekday()) % 7 or 7
    return (today + timedelta(days=ahead)).isoformat(), m.group(1).capitalize()


def _deliverables(sentence: str) -> List[str]:
    m = LIST_RE.search(sentence)
    if not m:
        return []
    items = [re.sub(r"^(?:a|an|the|some)\s+", "", x.strip(" ,"), flags=re.I) for x in re.split(r",|\band\b", m.group(1))]
    items = [i for i in items if 3 <= len(i) <= 60]
    return items if len(items) >= 2 else []


def _sentences(text: str) -> List[str]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if BULLET.match(line):
            out.append(line)
        else:
            out.extend(p.strip() for p in re.split(r"(?<=[.!?])\s+", line) if p.strip())
    return out


def fallback_analyze(text: str, filename: str = "") -> AnalysisResult:
    lines = _sentences(text)
    tasks: List[ExtractedTask] = []
    seen = set()
    for ln in lines:
        clean = BULLET.sub("", ln).strip()
        if len(clean) < 12 or len(clean) > 400:
            continue
        is_bullet = bool(BULLET.match(ln))
        items = _deliverables(clean)
        if items:
            due, unc = find_dates(clean)
            if due is None and not unc:
                unc = bool(WD_RE.search(clean))
            for it in items:
                if it.lower() in seen:
                    continue
                seen.add(it.lower())
                tasks.append(ExtractedTask(
                    title=f"Prepare {it}", description=f"Requested deliverable: {it}.", due_date=due, due_uncertain=unc,
                    importance="high", evidence=clean, suggested_next_action=f"Draft the {it} and check it against the request.",
                ))
            continue
        if not (ACTION.search(clean) and (is_bullet or "?" not in clean)):
            continue
        if re.match(r"^(subject|from|to|cc|date|sent)\s*:", clean, re.I):
            continue
        key = clean.lower()
        if key in seen:
            continue
        seen.add(key)
        due, unc = find_dates(clean)
        title = re.sub(r"^(please|kindly)\s+", "", clean, flags=re.I)
        title = title[:90].rstrip(" .,;:") + ("..." if len(title) > 90 else "")
        tasks.append(ExtractedTask(
            title=title[:1].upper() + title[1:], description=clean, due_date=due, due_uncertain=unc,
            importance="high" if URGENT.search(clean) else "medium", evidence=clean,
            suggested_next_action="Review the source sentence and confirm what is needed.",
        ))
        if len(tasks) >= 25:
            break
    dates = []
    for ln in lines:
        d, unc = find_dates(ln)
        if d or unc:
            dates.append(ImportantDate(date=d or "", label=ln[:120], uncertain=unc))
        if len(dates) >= 15:
            break
    first = next((l for l in lines if len(l) > 3), filename or "Untitled")
    subj = re.search(r"^subject\s*:\s*(.+)$", text, re.I | re.M)
    title = (subj.group(1).strip() if subj else first)[:100]
    orgs = sorted(set(re.findall(r"\b[A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)*\s+(?:Inc|Ltd|LLC|Corp|University|College|Bank|Technologies|Team)\b\.?", text)))[:10]
    low = text.lower()
    dtype = "email" if re.search(r"^(from|subject)\s*:", text, re.I | re.M) else "invoice" if "invoice" in low else "contract" if "agreement" in low else "assignment" if "assignment" in low else "other"
    summary = " ".join(lines[:3])[:400]
    return AnalysisResult(
        title=title, document_type=dtype, summary=summary, important_dates=dates, people_and_organizations=orgs, tasks=tasks,
        missing_information=["Rule-based extraction only: dependencies, risks and deliverables are not inferred."],
    )


def analyze_text(text: str, filename: str = "") -> Tuple[AnalysisResult, str, str]:
    """Returns (result, source, note). source is 'gemini' or 'fallback'."""
    try:
        return get_provider().analyze(text), "gemini", ""
    except AIUnavailable as e:
        return fallback_analyze(text, filename), "fallback", f"AI unavailable ({str(e).rstrip('.')}). Showing rule-based extraction, NOT AI results."
