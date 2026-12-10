"""The Hermes home is asked of Hermes on every call, never cached and never hard-coded."""

from __future__ import annotations

import os
import re
import sys
import types
from pathlib import Path

import pytest

from hail_hermes import home, models, store
from hail_hermes.audio import KokoroTTS, ParakeetSTT, _resolve_kokoro_model_dir

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ROOT = PLUGIN_ROOT / "hail_hermes"


def _voice_python(profile: Path) -> Path:
    if os.name == "nt":
        return profile / "voice-venv" / "Scripts" / "python.exe"
    return profile / "voice-venv" / "bin" / "python"


@pytest.fixture
def stub(monkeypatch, tmp_path):
    """A hermes_constants whose answer the test can move while HERMES_HOME points elsewhere."""
    answer = {"home": tmp_path / "profile-a"}
    module = types.SimpleNamespace(get_hermes_home=lambda: answer["home"])
    monkeypatch.setitem(sys.modules, "hermes_constants", module)
    monkeypatch.setenv("HERMES_HOME", str(tmp_path / "launch-profile"))
    monkeypatch.delenv("HAIL_HERMES_STATE", raising=False)
    monkeypatch.delenv("HERMES_POCKET_STATE", raising=False)
    return answer


def _dashboard_home():
    from hail_hermes.dashboard import plugin_api

    return plugin_api._hermes_home()


def test_every_reader_follows_get_hermes_home(stub):
    first = stub["home"]

    assert home.hermes_home() == first
    assert store.default_state_dir() == first / "hail-hermes"
    assert models.hermes_home() == first
    assert _dashboard_home() == first

    assert ParakeetSTT().python == str(_voice_python(first))
    assert ParakeetSTT().model_dir == str(first / "models" / "parakeet-tdt-0.6b-v3-int8")
    assert KokoroTTS().python == str(_voice_python(first))
    assert KokoroTTS().model_dir == str(first / "tts" / "kokoro")
    assert _resolve_kokoro_model_dir() == str(first / "tts" / "kokoro")


def test_answers_change_between_calls(stub):
    first = stub["home"]
    assert home.hermes_home() == first
    assert store.default_state_dir() == first / "hail-hermes"

    second = first.parent / "profile-b"
    stub["home"] = second

    assert home.hermes_home() == second
    assert store.default_state_dir() == second / "hail-hermes"
    assert models.hermes_home() == second
    assert _dashboard_home() == second
    assert ParakeetSTT().python == str(_voice_python(second))
    assert ParakeetSTT().model_dir == str(second / "models" / "parakeet-tdt-0.6b-v3-int8")
    assert KokoroTTS().python == str(_voice_python(second))
    assert KokoroTTS().model_dir == str(second / "tts" / "kokoro")


def test_explicit_state_dir_still_wins(stub, monkeypatch, tmp_path):
    explicit = tmp_path / "explicit-state"
    monkeypatch.setenv("HAIL_HERMES_STATE", str(explicit))

    assert store.default_state_dir() == explicit


def test_env_fallback_when_hermes_constants_is_absent(monkeypatch, tmp_path):
    monkeypatch.setitem(sys.modules, "hermes_constants", None)
    fallback = tmp_path / "from-env"
    monkeypatch.setenv("HERMES_HOME", str(fallback))

    assert home.hermes_home() == fallback


def test_no_shipped_code_hard_codes_a_home():
    env_read = re.compile(r"environ[^\n]*[\"']HERMES_HOME[\"']")
    offenders: list[str] = []
    for path in sorted(PACKAGE_ROOT.rglob("*.py")):
        if path == PACKAGE_ROOT / "home.py":
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if env_read.search(line) or "~/.hermes" in line:
                offenders.append(f"{path.relative_to(PLUGIN_ROOT)}:{number}: {line.strip()}")
    assert not offenders, "hard-coded home in:\n" + "\n".join(offenders)
