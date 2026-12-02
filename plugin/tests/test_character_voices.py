"""The two characters must never end up sharing a voice.

The owner's requirement is concrete: Hermes speaks with a male voice, the Nous girl keeps a female one.
Everything that could break that is pinned here — the shipped defaults, the Kokoro→edge mapping, and the
fact that the two settings keys are separate, so changing one cannot move the other.
"""
from __future__ import annotations

import pytest

from hail_hermes.hermes_voice import _edge_voice
from hail_hermes.settings import CHARACTERS, DEFAULTS


def test_shipped_defaults_are_a_male_hermes_and_a_female_nous() -> None:
    assert DEFAULTS["voice_hermes"], "Hermes must ship with a voice, not inherit the system default"
    assert DEFAULTS["voice_nous"], "the Nous girl must ship with a voice of her own"
    assert DEFAULTS["voice_hermes"] != DEFAULTS["voice_nous"], "two characters, one voice is the bug"


@pytest.mark.parametrize("spec, expected", [
    ("am_puck:0.5,am_adam:0.5", "en-US-GuyNeural"),   # what Hermes ships with
    ("am_adam", "en-US-GuyNeural"),
    ("af_heart", "en-US-AriaNeural"),                  # what the Nous girl ships with
    ("en-US-GuyNeural", "en-US-GuyNeural"),            # an edge id passes through
])
def test_kokoro_names_map_to_the_matching_edge_voice(spec: str, expected: str) -> None:
    assert _edge_voice(spec) == expected


def test_hermes_and_nous_still_resolve_to_different_voices() -> None:
    hermes = _edge_voice(DEFAULTS["voice_hermes"])
    nous = _edge_voice(DEFAULTS["voice_nous"])
    assert hermes and nous
    assert hermes != nous, "the characters would be indistinguishable by ear"


def test_every_shipped_character_declares_a_voice() -> None:
    # CHARACTERS is id -> {id, face, voice}: the field is `voice`, and every look must carry one or it
    # silently inherits whatever the system default happens to be.
    for character_id, character in CHARACTERS.items():
        assert character.get("voice"), f"{character_id} has no voice"


def test_the_male_and_female_sets_do_not_overlap() -> None:
    # Hermes is the male character; every Nous look is the female one. A Nous look drifting onto the
    # male voice (or the reverse) is exactly the regression the owner asked to prevent.
    hermes_voice = _edge_voice(CHARACTERS["hermes"]["voice"])
    nous_voices = {_edge_voice(c["voice"]) for cid, c in CHARACTERS.items() if cid.startswith("nous")}
    assert hermes_voice == "en-US-GuyNeural"
    assert nous_voices == {"en-US-AriaNeural"}


def test_the_deep_voice_is_the_male_one() -> None:
    # en-US-GuyNeural is Microsoft's male US voice; en-US-AriaNeural is the female one. Getting these
    # backwards is a silent regression that only shows up when someone listens.
    assert "Guy" in _edge_voice(DEFAULTS["voice_hermes"])
    assert "Aria" in _edge_voice(DEFAULTS["voice_nous"])
