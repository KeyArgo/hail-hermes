"""Regression tests for the second review of the release fixes (each fails if its fix is reverted)."""
from __future__ import annotations

import asyncio
import json
import os
import socket
import stat
import types
import uuid

import pytest

from hail_hermes import hub as hub_module
from hail_hermes import plugin_memory
from hail_hermes.settings import read_settings, update_settings
from hail_hermes.store import ensure_owner_only

from conftest import Client, running_hub


@pytest.mark.parametrize("value, expected", [
    (False, False), (True, True), ("false", False), ("False", False), ("0", False), ("off", False),
    ("true", True), ("1", True), ("on", True), (0, False), (1, True), ("maybe", None), (None, None),
])
def test_a_yes_no_setting_reads_the_text_the_watch_sends(value, expected):
    # The Wear codec sends every value as a string, and bool("false") is True.
    assert hub_module._setting_flag(value) is expected


async def test_the_watch_can_turn_speech_off_with_the_text_false(state_dir):
    async with running_hub(state_dir) as hub, Client.open(hub) as c:
        await c.pair()
        await c.send("set_setting", req="s1", key="speak", value="false")
        assert (await c.expect("settings_changed"))["speak_replies"] is False
        assert read_settings(state_dir)["speak_replies"] is False


def test_the_watch_switch_does_not_mute_the_desktop(tmp_path):
    hub = types.SimpleNamespace(store=types.SimpleNamespace(dir=tmp_path))
    update_settings(tmp_path, {"speak_replies": False})
    desktop = types.SimpleNamespace(device=types.SimpleNamespace(kind="desktop"))
    watch = types.SimpleNamespace(device=types.SimpleNamespace(kind="wear"))
    assert hub_module.PocketHub._replies_spoken(hub, desktop) is True
    assert hub_module.PocketHub._replies_spoken(hub, watch) is False


async def test_real_pairing_requests_are_numbered_in_order(state_dir):
    # The equal-clock test builds PendingPair by hand; this one goes through the hub's own _pair.
    async with running_hub(state_dir) as hub:
        device_id = str(uuid.uuid4())
        async with Client.open(hub) as first, Client.open(hub) as second:
            await first.hello(device_id)
            await first.expect("pair_pending")
            await second.hello(device_id)
            await second.expect("pair_pending")
            seqs = sorted(p.seq for p in hub.pending.values())
            assert len(seqs) == 2 and seqs[0] >= 1 and seqs[1] > seqs[0]


def test_one_unknown_switch_does_not_re_allow_the_others(tmp_path):
    (tmp_path / "settings.json").write_text(
        json.dumps({"watch_can_change": {"model": False, "added_later": True}}), encoding="utf-8"
    )
    assert read_settings(tmp_path)["watch_can_change"]["model"] is False


def test_saving_one_setting_keeps_keys_this_version_does_not_know(tmp_path):
    (tmp_path / "settings.json").write_text(
        json.dumps({"model": "m1", "added_later": {"x": 1}}), encoding="utf-8"
    )
    update_settings(tmp_path, {"provider": "p1"})
    on_disk = json.loads((tmp_path / "settings.json").read_text(encoding="utf-8"))
    assert on_disk["added_later"] == {"x": 1}
    assert on_disk["model"] == "m1" and on_disk["provider"] == "p1"


def test_a_file_repaired_after_the_bad_read_is_not_moved_aside(tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    path.write_text("{ broken", encoding="utf-8")
    real_read_bytes = type(path).read_bytes
    calls = {"n": 0}

    def read_bytes(self):
        calls["n"] += 1
        if calls["n"] == 2:  # a writer repaired it between the read and the move
            self.write_text(json.dumps({"model": "fixed"}), encoding="utf-8")
        return real_read_bytes(self)

    monkeypatch.setattr(type(path), "read_bytes", read_bytes)
    read_settings(tmp_path)
    assert json.loads(path.read_text(encoding="utf-8")) == {"model": "fixed"}
    assert not list(tmp_path.glob("settings.json.bad-*"))


@pytest.mark.skipif(os.name == "nt", reason="POSIX permission bits")
def test_files_from_an_earlier_version_are_tightened(tmp_path):
    log = tmp_path / "hub.log"
    log.write_text("old\n", encoding="utf-8")
    os.chmod(log, 0o644)
    ensure_owner_only(log)
    assert stat.S_IMODE(log.stat().st_mode) == 0o600

    facts = plugin_memory.facts_path(tmp_path)
    facts.parent.mkdir(parents=True, exist_ok=True)
    facts.write_text("- old fact\n", encoding="utf-8")
    os.chmod(facts, 0o644)
    plugin_memory.append_fact(tmp_path, "new fact")
    assert stat.S_IMODE(facts.stat().st_mode) == 0o600


async def test_a_stuck_device_does_not_hold_up_the_other_nudges(tmp_path, monkeypatch):
    monkeypatch.setattr(hub_module, "NUDGE_SEND_SECONDS", 0.2)
    from hail_hermes import nudges as nudges_api

    monkeypatch.setattr(nudges_api, "load", lambda d: [{"id": "n1", "text": "stretch"}])
    monkeypatch.setattr(nudges_api, "due", lambda rows, now: rows)
    marked = []
    monkeypatch.setattr(nudges_api, "mark_fired", lambda d, rows, now: marked.extend(rows))
    sent = []

    async def send(ws, msg):
        if ws == "stuck":
            await asyncio.sleep(3600)
        sent.append(ws)

    def session(ws):
        return types.SimpleNamespace(ws=ws, device=types.SimpleNamespace(caps={"push": True}, device_id=ws))

    hub = types.SimpleNamespace(
        store=types.SimpleNamespace(dir=tmp_path),
        sessions={"a": session("stuck"), "b": session("awake")},
        _send=send,
    )
    await asyncio.wait_for(hub_module.PocketHub._deliver_due_nudges(hub), 3)
    assert sent == ["awake"]
    assert [n["id"] for n in marked] == ["n1"]


def test_a_mac_whose_name_resolves_to_loopback_still_finds_its_lan_address(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("127.0.0.1", 0))])
    monkeypatch.setattr(hub_module, "_lan_ipv4_from_route", lambda: "192.168.1.20")
    assert hub_module._lan_ipv4_from_getaddrinfo() == {"192.168.1.20"}


@pytest.mark.skipif(os.name == "nt", reason="Windows does not enforce Unix permission bits")
def test_configured_memory_file_is_created_owner_only(tmp_path):
    from hail_hermes.quick import append_memory

    target = tmp_path / "notes" / "memory.md"
    old = os.umask(0o022)
    try:
        append_memory("the garage code is private", state_dir=tmp_path, memory_path=target)
    finally:
        os.umask(old)
    assert "garage code" in target.read_text(encoding="utf-8")
    assert stat.S_IMODE(target.stat().st_mode) == 0o600


@pytest.mark.skipif(os.name == "nt", reason="Windows does not enforce Unix permission bits")
def test_new_state_dir_is_owner_only(tmp_path):
    from hail_hermes.store import Store

    old = os.umask(0o022)
    try:
        store = Store(tmp_path / "fresh-state")
    finally:
        os.umask(old)
    assert stat.S_IMODE(store.dir.stat().st_mode) == 0o700
