"""Scheduled nudges: the promise the README made before the code existed.

The interesting cases are all about time, so `due()` is pure and takes the clock as an argument: a
nudge that fires twice, or one that arrives four hours late pretending to be timely, is worse than no
nudge at all.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from hail_hermes import nudges


def at(text: str) -> datetime:
    """A datetime in a known week: 2026-11-16 is a Monday."""
    return datetime.strptime(text, "%Y-%m-%d %H:%M")


def test_a_nudge_fires_at_its_time(tmp_path: Path) -> None:
    nudge = nudges.add(tmp_path, "Reply to Sam", "09:00")
    assert [n["id"] for n in nudges.due(nudges.load(tmp_path), at("2026-11-16 09:00"))] == [nudge["id"]]


def test_a_nudge_does_not_fire_before_its_time(tmp_path: Path) -> None:
    nudges.add(tmp_path, "Reply to Sam", "09:00")
    assert nudges.due(nudges.load(tmp_path), at("2026-11-16 08:59")) == []


def test_a_nudge_stops_being_useful_after_the_grace_window(tmp_path: Path) -> None:
    # A 09:00 nudge at 16:00 is not a nudge, it is a lie about the time.
    nudges.add(tmp_path, "Reply to Sam", "09:00")
    assert nudges.due(nudges.load(tmp_path), at("2026-11-16 16:00")) == []


def test_a_nudge_fires_inside_the_grace_window(tmp_path: Path) -> None:
    nudges.add(tmp_path, "Stretch", "09:00")
    assert nudges.due(nudges.load(tmp_path), at("2026-11-16 09:07"))


def test_a_nudge_fires_once_a_day(tmp_path: Path) -> None:
    nudges.add(tmp_path, "Stretch", "09:00")
    now = at("2026-11-16 09:00")
    fired = nudges.due(nudges.load(tmp_path), now)
    nudges.mark_fired(tmp_path, fired, now)
    assert nudges.due(nudges.load(tmp_path), at("2026-11-16 09:05")) == []
    # ...and again the next day.
    assert nudges.due(nudges.load(tmp_path), at("2026-11-17 09:00"))


def test_weekday_filter_is_respected(tmp_path: Path) -> None:
    nudges.add(tmp_path, "Weekly review", "09:00", "fri")
    assert nudges.due(nudges.load(tmp_path), at("2026-11-16 09:00")) == []   # Monday
    assert nudges.due(nudges.load(tmp_path), at("2026-11-20 09:00"))         # Friday


def test_disabled_nudges_never_fire(tmp_path: Path) -> None:
    nudge = nudges.add(tmp_path, "Stretch", "09:00")
    rows = nudges.load(tmp_path)
    rows[0]["enabled"] = False
    nudges.save(tmp_path, rows)
    assert nudges.due(nudges.load(tmp_path), at("2026-11-16 09:00")) == []
    assert nudge["id"]


@pytest.mark.parametrize("raw, expected", [
    ("09:00", "09:00"), ("9:00", "09:00"), ("7pm", "19:00"), ("7:30pm", "19:30"),
    ("12am", "00:00"), ("12pm", "12:00"), ("00:05", "00:05"),
])
def test_times_are_parsed_the_way_people_type_them(raw: str, expected: str) -> None:
    assert nudges.parse_time(raw) == expected


@pytest.mark.parametrize("bad", ["", "later", "25:00", "09:75", "9:xx"])
def test_bad_times_are_refused_with_words(bad: str) -> None:
    with pytest.raises(ValueError):
        nudges.parse_time(bad)


def test_days_accept_short_names_and_dedupe() -> None:
    assert nudges.parse_days("mon,wed,mon") == [0, 2]
    assert nudges.parse_days("") == []
    assert nudges.parse_days(None) == []


def test_an_unknown_day_is_refused() -> None:
    with pytest.raises(ValueError):
        nudges.parse_days("funday")


def test_a_nudge_needs_something_to_say(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        nudges.add(tmp_path, "   ", "09:00")


def test_a_nudge_is_short_enough_for_a_wrist(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        nudges.add(tmp_path, "x" * 301, "09:00")


def test_remove_reports_whether_it_removed_anything(tmp_path: Path) -> None:
    nudge = nudges.add(tmp_path, "Stretch", "09:00")
    assert nudges.remove(tmp_path, nudge["id"]) is True
    assert nudges.remove(tmp_path, nudge["id"]) is False
    assert nudges.load(tmp_path) == []


def test_a_corrupt_file_does_not_take_the_hub_down(tmp_path: Path) -> None:
    (tmp_path / "nudges.json").write_text("{not json", encoding="utf-8")
    assert nudges.load(tmp_path) == []


def test_one_bad_time_does_not_block_every_other_nudge(tmp_path: Path) -> None:
    # A hand-edited "at" used to raise out of due(), so no nudge ever arrived again.
    good = nudges.add(tmp_path, "Reply to Sam", "09:00")
    rows = nudges.load(tmp_path)
    rows.append({"id": "bad-hour", "text": "no time", "at": "25:99", "days": [], "enabled": True})
    rows.append({"id": "bad-type", "text": "no time", "at": 900, "days": [], "enabled": True})
    rows.append({"id": "bad-days", "text": "no days", "at": "09:00", "days": "mon", "enabled": True})
    nudges.save(tmp_path, rows)

    fired = nudges.due(nudges.load(tmp_path), at("2026-11-16 09:00"))
    assert [n["id"] for n in fired] == [good["id"]]


def test_describe_reads_like_a_schedule(tmp_path: Path) -> None:
    nudge = nudges.add(tmp_path, "Reply to Sam", "7pm", "mon,thu")
    line = nudges.describe(nudge)
    assert "19:00" in line and "mon, thu" in line and "Reply to Sam" in line


def _tick_hub(tmp_path: Path, send):
    from types import SimpleNamespace

    from hail_hermes.hub import PocketHub

    hub = PocketHub.__new__(PocketHub)  # no sockets: only the delivery rule is under test
    hub.store = SimpleNamespace(dir=tmp_path)
    hub.sessions = {
        name: SimpleNamespace(device=SimpleNamespace(device_id=name, caps={"push": True}), ws=name)
        for name in ("good", "bad")
    }
    hub._send = send
    return hub


def _one_due_nudge(monkeypatch, tmp_path: Path) -> list:
    row = {"id": "n1", "text": "Stand up", "at": "09:00", "days": [], "enabled": True, "last_fired": ""}
    monkeypatch.setattr(nudges, "load", lambda _dir: [row])
    monkeypatch.setattr(nudges, "due", lambda rows, _now: list(rows))
    marked: list = []
    monkeypatch.setattr(nudges, "mark_fired", lambda _dir, rows, _now: marked.extend(rows))
    return marked


async def test_one_dead_socket_does_not_block_a_nudge_for_the_others(tmp_path: Path, monkeypatch) -> None:
    marked = _one_due_nudge(monkeypatch, tmp_path)
    sent = []

    async def send(ws, message):
        if ws == "bad":
            raise RuntimeError("socket closed")
        sent.append(message)

    await _tick_hub(tmp_path, send)._deliver_due_nudges()
    assert [m["body"] for m in sent] == ["Stand up"], "the healthy device still hears it"
    assert [n["id"] for n in marked] == ["n1"], "a delivered nudge is not sent again next tick"


async def test_a_nudge_nobody_received_is_not_marked_fired(tmp_path: Path, monkeypatch) -> None:
    marked = _one_due_nudge(monkeypatch, tmp_path)

    async def send(ws, message):
        raise RuntimeError("socket closed")

    hub = _tick_hub(tmp_path, send)
    await hub._deliver_due_nudges()  # a failing send must not escape the tick either
    assert marked == [], "nothing was delivered, so it must be retried"
