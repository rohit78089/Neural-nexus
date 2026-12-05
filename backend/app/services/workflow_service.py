import json
from typing import List
from .priority_service import parse_date

PRI = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def order_tasks(tasks: List[dict]) -> List[dict]:
    """Dependency-respecting order; ties broken by due date then priority."""
    by_title = {t["title"].strip().lower(): t for t in tasks}
    deps = {}
    for t in tasks:
        d = []
        for name in json.loads(t.get("dependencies") or "[]"):
            dt = by_title.get(str(name).strip().lower())
            if dt and dt["id"] != t["id"]:
                d.append(dt["id"])
        deps[t["id"]] = d

    def key(t):
        due = parse_date(t["due_date"])
        return (due.toordinal() if due else 10**7, PRI.get(t["priority"], 2))

    remaining = sorted(tasks, key=key)
    done, out = set(), []
    while remaining:
        pick = next((t for t in remaining if all(d in done for d in deps[t["id"]])), remaining[0])
        remaining.remove(pick)
        done.add(pick["id"])
        out.append(pick)
    return out


def build_steps(tasks: List[dict]) -> List[dict]:
    ordered = order_tasks(tasks)
    pos = {t["id"]: i + 1 for i, t in enumerate(ordered)}
    by_title = {t["title"].strip().lower(): t for t in ordered}
    steps = []
    for i, t in enumerate(ordered, 1):
        dep_ids = []
        for name in json.loads(t.get("dependencies") or "[]"):
            dt = by_title.get(str(name).strip().lower())
            if dt and dt["id"] != t["id"]:
                dep_ids.append(dt["id"])
        steps.append({
            "order": i, "task_id": t["id"], "title": t["title"], "priority": t["priority"], "due_date": t["due_date"],
            "suggested_action": t.get("next_action") or "Start this task and mark it complete when done.",
            "depends_on": dep_ids, "depends_on_steps": [pos[d] for d in dep_ids],
        })
    return steps
