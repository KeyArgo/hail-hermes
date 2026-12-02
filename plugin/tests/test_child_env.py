"""A helper process must not inherit credentials it has no use for.

Reviewer's item 2 on #154028: the TTS/STT worker, ffmpeg and the command backends were handed
`dict(os.environ)`, so every API key the desktop app held was visible to a subprocess that only has to
turn audio into text. These tests hold the allow-list in place.
"""
from __future__ import annotations

import os

from hail_hermes.audio import child_env


def test_a_credential_is_not_passed_to_a_child(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-leak")
    monkeypatch.setenv("FLEET_API_KEY", "fleet-should-not-leak")
    env = child_env()
    assert "ANTHROPIC_API_KEY" not in env
    assert "FLEET_API_KEY" not in env


def test_the_things_a_process_needs_are_kept(monkeypatch) -> None:
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    monkeypatch.setenv("POCKET_TTS_ENGINE", "kokoro")
    env = child_env()
    assert env["PATH"] == "/usr/bin:/bin"
    assert env["POCKET_TTS_ENGINE"] == "kokoro", "the plugin's own settings must still reach its worker"


def test_windows_needs_systemroot_or_nothing_starts(monkeypatch) -> None:
    # On Windows a child python without SYSTEMROOT cannot even initialise; dropping it would trade a
    # leak for a crash.
    monkeypatch.setenv("SYSTEMROOT", "C:\\Windows")
    assert child_env().get("SYSTEMROOT") == "C:\\Windows"


def test_extra_values_are_merged_on_request() -> None:
    # Callers that genuinely need to add something say so, instead of opening the whole environment.
    assert child_env({"LD_LIBRARY_PATH": "/gpu/lib"}).get("LD_LIBRARY_PATH") == "/gpu/lib"


def test_the_result_is_a_copy_not_the_live_environment() -> None:
    env = child_env()
    env["PATH"] = "/tampered"
    assert os.environ.get("PATH") != "/tampered"
