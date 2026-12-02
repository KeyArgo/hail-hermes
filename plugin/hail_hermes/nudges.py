"""Scheduled nudges — the agent starting the conversation, without a model call.

The README has claimed "the agent starts the conversation" since the first draft; there was no
scheduler behind it. This is that scheduler, kept deliberately small and honest:

* a nudge is a line of text, a wall-clock time, and either every day or a set of weekdays;
* the hub ticks every 30 s and delivers a notification to a connected device when one is due;
* "due" means: enabled, the weekday matches, the clock is inside a short grace window after the time,
  and it has not already fired for that day.

No model is involved, so a nudge costs nothing and cannot fail in a way that needs a network call.
Missed nudges expire quietly: a 09:00 nudge that the computer slept through does not arrive at 4 pm
pretending to be timely, because a nudge that is hours late is a worse experience than a missed one.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

GRACE = timedelta(minutes=10)  # how late a nudge may still fire
DAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _path(state_dir: "Path | str | None") -> Path:
    """Resolve the state directory the same way settings do: None means the profile's default.

    The CLI passes None unless --state-dir was given, so accepting only a Path made `hermes hail nudge
    add` fail with a TypeError instead of writing a nudge.
    """
    if state_dir:
        return Path(state_dir).expanduser() / "nudges.json"
    from .store import default_state_dir

    return default_state_dir() / "nudges.json"


def load(state_dir: Path) -> list[dict[str, Any]]:
    path = _path(state_dir)
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = raw.get("nudges") if isinstance(raw, dict) else raw
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def save(state_dir: Path, nudges: list[dict[str, Any]]) -> None:
    path = _path(state_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    from .store import atomic_write

    # Owner-only, like settings and tokens: a nudge can name a person or a place.
    atomic_write(path, json.dumps({"nudges": nudges}, indent=2))


def parse_time(value: str) -> str:
    """Accept 9:00, 09:00, 9am, 9:30pm — and return 24-hour HH:MM, because that is what is compared."""
    text = str(value or "").strip().lower().replace(" ", "")
    if not text:
        raise ValueError("a time is required, like 09:00 or 7pm")
    meridiem = ""
    if text.endswith("am") or text.endswith("pm"):
        meridiem = text[-2:]
        text = text[:-2]
    if ":" not in text:
        text += ":00"
    try:
        hour_text, minute_text = text.split(":", 1)
        hour, minute = int(hour_text), int(minute_text)
    except (TypeError, ValueError):
        raise ValueError(f"'{value}' is not a time — try 09:00 or 7pm") from None
    if meridiem == "pm" and hour < 12:
        hour += 12
    if meridiem == "am" and hour == 12:
        hour = 0
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        raise ValueError(f"'{value}' is not a time — hours are 0-23 and minutes 0-59")
    return f"{hour:02d}:{minute:02d}"


def parse_days(value: str | list[str] | None) -> list[int]:
    """'mon,wed' or ['mon'] → [0, 2]. An empty value means every day."""
    if value is None:
        return []
    items = value if isinstance(value, list) else str(value).split(",")
    days: list[int] = []
    for item in items:
        name = str(item).strip().lower()[:3]
        if not name:
            continue
        if name not in DAY_NAMES:
            raise ValueError(f"'{item}' is not a weekday — use mon, tue, wed, thu, fri, sat, sun")
        index = DAY_NAMES.index(name)
        if index not in days:
            days.append(index)
    return sorted(days)


def add(state_dir: Path, text: str, at: str, days: str | list[str] | None = None) -> dict[str, Any]:
    body = str(text or "").strip()
    if not body:
        raise ValueError("a nudge needs something to say")
    if len(body) > 300:
        raise ValueError("keep a nudge under 300 characters — it is read on a wrist")
    nudge = {
        "id": uuid.uuid4().hex[:8],
        "text": body,
        "at": parse_time(at),
        "days": parse_days(days),
        "enabled": True,
        "last_fired": "",
    }
    rows = load(state_dir)
    rows.append(nudge)
    save(state_dir, rows)
    return nudge


def remove(state_dir: Path, nudge_id: str) -> bool:
    rows = load(state_dir)
    keep = [row for row in rows if str(row.get("id")) != str(nudge_id)]
    if len(keep) == len(rows):
        return False
    save(state_dir, keep)
    return True


def due(nudges: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """Nudges that should fire at `now`. Pure, so the edge cases are testable without a clock.

    A malformed entry is skipped and logged, not raised: one hand-edited `at` used to take the
    whole schedule down, so every other nudge quietly stopped arriving.
    """
    fired: list[dict[str, Any]] = []
    today = now.date().isoformat()
    for nudge in nudges:
        if not nudge.get("enabled", True):
            continue
        try:
            days = nudge.get("days") or []
            if days and now.weekday() not in days:
                continue
            hour, minute = (int(part) for part in str(nudge.get("at", "")).split(":", 1))
            scheduled = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        except (TypeError, ValueError):
            log.warning("skipping nudge %s: %r is not a time", nudge.get("id"), nudge.get("at"))
            continue
        if now < scheduled:
            continue
        if now - scheduled > GRACE:
            continue  # too late to be useful; skip rather than lie about the time
        if str(nudge.get("last_fired") or "").startswith(today):
            continue
        fired.append(nudge)
    return fired


def mark_fired(state_dir: Path, nudges: list[dict[str, Any]], now: datetime) -> None:
    if not nudges:
        return
    ids = {str(nudge.get("id")) for nudge in nudges}
    stamp = now.strftime("%Y-%m-%dT%H:%M")
    rows = load(state_dir)
    for row in rows:
        if str(row.get("id")) in ids:
            row["last_fired"] = stamp
    save(state_dir, rows)


def describe(nudge: dict[str, Any]) -> str:
    days = nudge.get("days") or []
    when = "every day" if not days else ", ".join(DAY_NAMES[day] for day in days if 0 <= day <= 6)
    return f"{nudge.get('id')}  {nudge.get('at')} {when}  {nudge.get('text')}"
