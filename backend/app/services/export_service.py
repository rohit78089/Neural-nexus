import re
from datetime import datetime, timedelta, timezone
from typing import List
from icalendar import Calendar, Event

LINE = re.compile(r"^\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(.+?)\s*$")


def parse_calendar_content(content: str) -> List[tuple]:
    out = []
    for ln in content.splitlines():
        m = LINE.match(ln)
        if m:
            try:
                out.append((datetime.strptime(m[1], "%Y-%m-%d").date(), m[2]))
            except ValueError:
                pass
    return out


def build_ics(content: str, action_id: str) -> bytes:
    cal = Calendar()
    cal.add("prodid", "-//NEXUSFLOW AI//EN")
    cal.add("version", "2.0")
    for i, (d, title) in enumerate(parse_calendar_content(content)):
        ev = Event()
        ev.add("summary", title)
        ev.add("dtstart", d)
        ev.add("dtend", d + timedelta(days=1))
        ev.add("dtstamp", datetime.now(timezone.utc))
        ev.add("uid", f"{action_id}-{i}@nexusflow.local")
        cal.add_component(ev)
    return cal.to_ical()
