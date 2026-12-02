"""Facts the watch asks Hermes to remember.

Kept in a plugin-owned file, not appended to Hermes' own `MEMORY.md`. Core's memory file has an entry
format and a safety scan that a plugin writing raw lines bypasses; the honest arrangement (and the one
reviewer asked for on #154028, item 3) is to keep these facts here and read them in quick mode.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import filelock

MAX_FACT_CHARS = 300
FILE_NAME = "quick-memory.md"

_HEADER = (
    "# Hail Hermes — quick memory\n\n"
    "Facts you asked Hermes to remember by voice, newest last. This file belongs to the plugin; "
    "Hermes' own MEMORY.md is left alone.\n\n"
)


def facts_path(state_dir: str | Path | None) -> Path:
    """`<state>/quick-memory.md` — the only memory file this plugin writes."""
    if state_dir is None:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "hermes" / "hail-hermes"
    else:
        base = Path(state_dir).expanduser()
    return base / FILE_NAME


def append_fact(state_dir: str | Path | None, fact: str) -> Path:
    """Append `- fact`, capped, under an exclusive lock so two turns cannot interleave."""
    cleaned = " ".join(str(fact).strip().split())[:MAX_FACT_CHARS].strip()
    if not cleaned:
        raise ValueError("memory fact must not be empty")
    target = facts_path(state_dir)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "a+", encoding="utf-8") as fh:
        filelock.lock(fh)
        try:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            if size == 0:
                fh.write(_HEADER)
            else:
                fh.seek(size - 1, os.SEEK_SET)
                if fh.read(1) != "\n":
                    fh.write("\n")
            fh.write(f"- {cleaned}\n")
            fh.flush()
        finally:
            filelock.unlock(fh)
    return target
