"""Private files stay private.

Settings and tokens were already owner-only; the files these tests cover were created with the
umask (usually 0o644), which let anyone else on the machine read what was said out loud. Windows
does not enforce Unix permission bits, so every assertion here is POSIX-only.
"""
from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from hail_hermes import nudges, plugin_memory
from hail_hermes.store import Store, ensure_owner_only

posix_only = pytest.mark.skipif(os.name == "nt", reason="Windows does not enforce Unix permission bits")


def mode_of(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


@posix_only
def test_quick_memory_is_owner_only(tmp_path: Path) -> None:
    path = plugin_memory.append_fact(tmp_path, "the spare key is with next door")

    assert mode_of(path) == 0o600
    assert "the spare key is with next door" in path.read_text(encoding="utf-8")


@posix_only
def test_nudges_file_is_owner_only(tmp_path: Path) -> None:
    nudges.add(tmp_path, "Stretch", "09:00")

    assert mode_of(tmp_path / "nudges.json") == 0o600
    assert nudges.load(tmp_path)  # and still readable by its owner


@posix_only
def test_live_snapshot_is_owner_only(tmp_path: Path) -> None:
    store = Store(tmp_path)
    store.write_live({"port": 8767, "pid": 4321})

    assert mode_of(store.live_path) == 0o600
    assert (store.read_live() or {})["port"] == 8767


@posix_only
def test_turn_log_and_hub_log_are_created_owner_only(tmp_path: Path) -> None:
    from hail_hermes.hub import _append_jsonl

    turns = tmp_path / "turns.jsonl"
    _append_jsonl(turns, {"type": "ask", "text": "what is on my calendar"})
    _append_jsonl(turns, {"type": "answer", "text": "nothing until noon"})

    log_path = tmp_path / "hub.log"
    ensure_owner_only(log_path)

    assert mode_of(turns) == 0o600
    assert len(turns.read_text(encoding="utf-8").splitlines()) == 2  # still appending, not truncating
    assert mode_of(log_path) == 0o600


def test_ensure_owner_only_leaves_an_existing_file_alone(tmp_path: Path) -> None:
    """An existing file keeps its contents; the helper only creates what is missing."""
    path = tmp_path / "hub.log"
    path.write_text("earlier line\n", encoding="utf-8")

    ensure_owner_only(path)

    assert path.read_text(encoding="utf-8") == "earlier line\n"
