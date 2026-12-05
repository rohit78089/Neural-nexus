from datetime import date, datetime
from typing import Optional, Tuple

IMPORTANCE = {"low": 0, "medium": 1, "high": 2}


def parse_date(s: Optional[str]) -> Optional[date]:
    if not s:
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def score_priority(due: Optional[str], importance: str, dependents: int, today: Optional[date] = None) -> Tuple[str, str]:
    """Explainable rules: urgency (0-4) + importance (0-2) + dependents (0-2)."""
    today = today or date.today()
    reasons = []
    d = parse_date(due)
    if d is None:
        urgency = 0
        reasons.append("no known deadline (urgency +0)")
    else:
        days = (d - today).days
        if days < 0:
            urgency = 4; reasons.append(f"overdue by {-days}d (urgency +4)")
        elif days <= 2:
            urgency = 4; reasons.append(f"due in {days}d (urgency +4)")
        elif days <= 7:
            urgency = 3; reasons.append(f"due in {days}d (urgency +3)")
        elif days <= 21:
            urgency = 2; reasons.append(f"due in {days}d (urgency +2)")
        else:
            urgency = 1; reasons.append(f"due in {days}d (urgency +1)")
    imp = IMPORTANCE.get((importance or "medium").lower(), 1)
    reasons.append(f"{importance} importance (+{imp})")
    dep = min(dependents, 2)
    if dep:
        reasons.append(f"{dependents} task(s) depend on it (+{dep})")
    total = urgency + imp + dep
    level = "Critical" if total >= 6 else "High" if total >= 4 else "Medium" if total >= 2 else "Low"
    return level, f"Score {total}: " + ", ".join(reasons)
