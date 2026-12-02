"""Every persona answers the question first; nobody introduces themselves on a wrist.

Owner: 'regardless of the persona they cut to the chase ... the watch doesn't need to introduce itself'.
"""
from __future__ import annotations

from hail_hermes.quick import QuickAgent


def _agent(tmp_path, soul_text: str) -> QuickAgent:
    soul = tmp_path / "soul.md"
    soul.write_text(soul_text, encoding="utf-8")
    return QuickAgent("http://127.0.0.1:9/v1", "test-model", soul_path=soul, state_dir=tmp_path)


def test_the_directive_is_present_for_any_persona(tmp_path) -> None:
    for soul in ("You are a grumpy pirate.", "You are a calm engineer.", ""):
        prompt = _agent(tmp_path, soul).system_prompt.lower()
        assert "never introduce yourself" in prompt, soul
        assert "answer what was asked" in prompt, soul


def test_the_persona_voice_is_still_theirs(tmp_path) -> None:
    prompt = _agent(tmp_path, "You are a grumpy pirate.").system_prompt
    assert "grumpy pirate" in prompt
    assert prompt.index("grumpy pirate") < prompt.index("Never introduce yourself"), (
        "the character must come first, the delivery rule after it"
    )
