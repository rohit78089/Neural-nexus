"""Free-course catalog loader, search, and recommendation helpers."""
import json
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "course_catalog.json"
LEVELS = ("beginner", "intermediate", "advanced")


@lru_cache(maxsize=1)
def _catalog() -> Dict:
    with open(CATALOG_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    courses = raw.get("courses", raw if isinstance(raw, list) else [])
    categories = raw.get("categories") or []
    normalized = []
    seen_categories = []
    for c in courses:
        category = str(c.get("category", "")).strip()
        level = str(c.get("level", "beginner")).strip().lower()
        topics = [str(t).strip() for t in (c.get("topics") or []) if str(t).strip()]
        item = {
            "id": str(c.get("id", "")).strip(),
            "title": str(c.get("title", "")).strip(),
            "category": category,
            "level": level if level in LEVELS else "beginner",
            "source": str(c.get("source", "")).strip(),
            "source_url": str(c.get("source_url", "")).strip(),
            "topics": topics,
        }
        if not item["id"] or not item["title"]:
            continue
        normalized.append(item)
        if category and category not in seen_categories:
            seen_categories.append(category)
    ordered = [c for c in (categories or seen_categories) if c in seen_categories]
    ordered += [c for c in seen_categories if c not in ordered]
    return {"courses": normalized, "categories": ordered}


def all_courses() -> List[dict]:
    return list(_catalog()["courses"])


def categories() -> List[str]:
    return list(_catalog()["categories"])


def catalog_size() -> int:
    return len(_catalog()["courses"])


def get_course(course_id: Optional[str]) -> Optional[dict]:
    if not course_id:
        return None
    wanted = course_id.strip().lower()
    for c in _catalog()["courses"]:
        if c["id"].lower() == wanted:
            return dict(c)
    return None


def search_courses(q: Optional[str] = None, category: Optional[str] = None) -> List[dict]:
    needle = (q or "").strip().lower()
    wanted_category = (category or "").strip().lower()
    out = []
    for c in _catalog()["courses"]:
        if wanted_category and wanted_category not in ("all", "all categories"):
            if c["category"].lower() != wanted_category:
                continue
        if needle:
            haystack = " ".join([
                c["title"], c["category"], c["level"], c["source"], " ".join(c["topics"]),
            ]).lower()
            if needle not in haystack:
                continue
        out.append(dict(c))
    category_rank = {name: i for i, name in enumerate(categories())}
    out.sort(key=lambda c: (category_rank.get(c["category"], 999), c["title"].lower()))
    return out


def recommend_course(subject: str, topic: Optional[str] = None, preferred: Optional[dict] = None) -> Optional[dict]:
    """Return the best matching free catalog course for a subject/weak topic."""
    if preferred:
        return dict(preferred)
    text = f"{subject or ''} {topic or ''}".strip().lower()
    if not text:
        return None
    tokens = {t for t in text.replace(",", " ").replace("/", " ").split() if len(t) > 3}
    best = None
    best_score = 0
    for c in _catalog()["courses"]:
        score = 0
        title_low = c["title"].lower()
        if title_low and title_low in text:
            score += 8
        for t in c["topics"]:
            tl = t.lower()
            if tl and tl in text:
                score += 4
            elif tokens and any(word in tl for word in tokens):
                score += 1
        if c["category"].lower() in text:
            score += 2
        for word in title_low.replace("&", " ").replace("-", " ").split():
            if len(word) > 3 and word in tokens:
                score += 1
        if score > best_score:
            best_score = score
            best = c
    return dict(best) if best and best_score >= 2 else None
