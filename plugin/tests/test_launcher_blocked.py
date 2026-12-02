"""The failure that cost hours: Windows Application Control blocking Hermes' own launcher.

Its symptoms point everywhere else — watch offline, hub down, `Permission denied` in a shell, a plugin
that looks half-installed — so the doctor has to name it first, in plain words, with the one fix that
actually works.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from hail_hermes import doctor


def test_a_blocked_launcher_is_reported_as_blocked(monkeypatch) -> None:
    def blocked(argv, **kwargs):
        raise OSError(22, "An Application Control policy has blocked this file")

    monkeypatch.setattr(doctor.subprocess, "run", blocked)
    blocked_now, detail = doctor.launcher_blocked()
    assert blocked_now is True
    assert "blocked" in detail.lower()


def test_the_windows_error_number_counts_even_without_a_useful_message(monkeypatch) -> None:
    # Errno 4551 is what Windows actually reports; the message is not always helpful.
    class _Err(OSError):
        winerror = 4551

    def blocked(argv, **kwargs):
        raise _Err(4551, "unspecified error")

    monkeypatch.setattr(doctor.subprocess, "run", blocked)
    assert doctor.launcher_blocked()[0] is True


def test_a_working_launcher_is_not_a_problem(monkeypatch) -> None:
    monkeypatch.setattr(
        doctor.subprocess, "run",
        lambda argv, **kwargs: subprocess.CompletedProcess(argv, 0, "hermes 1.0.0", ""),
    )
    assert doctor.launcher_blocked()[0] is False


def test_no_launcher_on_disk_is_not_the_same_as_blocked(monkeypatch) -> None:
    monkeypatch.setattr(doctor, "hermes_launcher_path", lambda: None)
    assert doctor.launcher_blocked() == (False, "")


def test_the_check_is_named_first_and_explains_the_cascade(monkeypatch) -> None:
    # A blocked launcher explains why the hub, and therefore the watch, will never come up.
    monkeypatch.setattr(doctor, "launcher_blocked", lambda: (True, "An Application Control policy has blocked this file"))
    checks = doctor.run_checks(status={"running": False}, settings_reader=lambda _d: {"lan_enabled": False})
    assert checks[0]["id"] == "launcher", "the root cause must be the first line a person reads"
    assert checks[0]["ok"] is False
    assert "Smart App Control" in (checks[0]["fix"] or "")


def test_a_healthy_launcher_does_not_raise_a_false_alarm(monkeypatch) -> None:
    monkeypatch.setattr(doctor, "launcher_blocked", lambda: (False, ""))
    checks = doctor.run_checks(status={"running": True, "devices": []}, settings_reader=lambda _d: {"lan_enabled": True})
    assert checks[0]["id"] == "launcher"
    assert checks[0]["ok"] is True
