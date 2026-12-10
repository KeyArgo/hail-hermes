"""The Hermes home, resolved through ``hermes_constants`` on every call."""

from __future__ import annotations

import os
from pathlib import Path


def hermes_home() -> Path:
    """The Hermes home of the profile this call runs for, as Hermes resolves it, asked on every call.

    One gateway or dashboard serves several profiles and its environment holds only the launch
    profile's HERMES_HOME; get_hermes_home() honours the profile Hermes binds per request. The fallback
    is for a process without hermes_constants (the standalone hub, tests).
    """
    try:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home())
    except Exception:
        env = os.environ.get("HERMES_HOME", "").strip()
        if env:
            return Path(env).expanduser()
        if os.name == "nt":
            local = os.environ.get("LOCALAPPDATA", "").strip()
            base = Path(local) if local else Path.home() / "AppData" / "Local"
            return base / "hermes"
        return Path.home() / ".hermes"
