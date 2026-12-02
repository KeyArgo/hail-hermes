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


def test_describe_reads_like_a_schedule(tmp_path: Path) -> None:
    nudge = nudges.add(tmp_path, "Reply to Sam", "7pm", "mon,thu")
    line = nudges.describe(nudge)
    assert "19:00" in line and "mon, thu" in line and "Reply to Sam" in line
