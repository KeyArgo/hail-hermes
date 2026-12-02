"""Every setting the watch needs must actually reach it.

The gap this closes: the watch used to learn settings only when it asked, so a change made on the
desktop could sit unseen until the watch reconnected, and only 9 of 24 settings were ever sent.
"""
from __future__ import annotations

from hail_hermes.settings import DEFAULTS, WATCH_SETTINGS_FIELDS


class _FakeWS:
    def __init__(self) -> None:
        self.sent: list[str] = []

    async def send(self, raw: str) -> None:
        self.sent.append(raw)


class _FakeSession:
    def __init__(self) -> None:
        self.ws = _FakeWS()


async def _hub_with_devices(state_dir, tmp_path, count=2):
    from hail_hermes.hub import PocketHub

    hub = PocketHub.__new__(PocketHub)  # no sockets, no threads: only the payload and the broadcast are under test
    class _Store:
        dir = state_dir
    hub.store = _Store()
    hub.sessions = {f"dev{i}": _FakeSession() for i in range(count)}

    async def _send(ws, message):
        import json

        await ws.send(json.dumps(message))

    hub._send = _send
    hub._watch_presets = lambda: []
    return hub


def test_the_declared_list_names_real_settings() -> None:
    unknown = [field for field in WATCH_SETTINGS_FIELDS if field not in DEFAULTS]
    assert not unknown, f"these are not settings at all: {unknown}"


def test_a_new_setting_cannot_silently_miss_the_watch() -> None:
    # The list is the contract: everything the watch needs is in it, and nothing holding a secret is.
    secretish = {"quick_url", "quick_endpoints", "quick_model", "quick_backend", "memory_path", "soul_path"}
    assert not (set(WATCH_SETTINGS_FIELDS) & secretish), "a credential or local path must not be sent to a watch"


async def test_every_declared_field_is_in_the_payload(state_dir) -> None:
    hub = await _hub_with_devices(state_dir, state_dir.parent)
    payload = hub._watch_settings_payload()
    missing = [field for field in WATCH_SETTINGS_FIELDS if field not in payload]
    assert not missing, f"the watch would never see: {missing}"
    assert payload["presets"] == [] and "rev" in payload
    assert set(payload["can_change"]) == {"character", "voice", "model", "session", "speak"}


async def test_the_payload_never_carries_a_credential(state_dir) -> None:
    hub = await _hub_with_devices(state_dir, state_dir.parent)
    payload = hub._watch_settings_payload()
    blob = repr(payload).lower()
    for forbidden in ("api_key", "apikey", "token", "secret", "password"):
        assert forbidden not in blob


async def test_broadcast_reaches_every_connected_device(state_dir) -> None:
    hub = await _hub_with_devices(state_dir, state_dir.parent, count=3)
    sent = await hub._broadcast_settings("changed")
    assert sent == 3
    for session in hub.sessions.values():
        assert len(session.ws.sent) == 1
        assert '"settings"' in session.ws.sent[0]


async def test_one_dead_socket_does_not_stop_the_others(state_dir) -> None:
    hub = await _hub_with_devices(state_dir, state_dir.parent, count=3)

    async def _send(ws, message):
        import json

        if ws is hub.sessions["dev0"].ws:
            raise RuntimeError("socket closed")
        await ws.send(json.dumps(message))

    hub._send = _send
    sent = await hub._broadcast_settings("changed")
    assert sent == 2, "a closed socket must be skipped, not abort the whole push"

async def test_a_sleeping_watch_cannot_stall_the_push(state_dir) -> None:
    """A watch that went to sleep without closing its socket must not hold the push open.

    Found by hand: the forced push appeared to hang. The cause was not the broadcast, but a send that
    never returns is exactly the shape that would hang it, so the send is bounded and pinned here.
    """
    import asyncio

    hub = await _hub_with_devices(state_dir, state_dir.parent, count=2)

    class _Sleeping:
        async def send(self, raw):
            await asyncio.sleep(10)  # never finishes

    hub.sessions["dev0"].ws = _Sleeping()
    started = asyncio.get_running_loop().time()
    sent = await hub._broadcast_settings("changed")
    elapsed = asyncio.get_running_loop().time() - started
    assert sent == 1, "the healthy device still gets its settings"
    assert elapsed < 5, "the push returned promptly instead of waiting on the sleeping socket"


async def test_connecting_is_enough_to_be_sent_the_settings(state_dir) -> None:
    """The push belongs to connecting, not to a voice command.

    It used to sit inside the "switch to quick ask" branch, so a watch that simply connected was
    never told anything until it asked.
    """
    from conftest import Client, running_hub

    async with running_hub(state_dir) as hub:
        async with Client.open(hub) as c:
            device_id, token, _ = await c.pair()
            assert c.connect_settings is not None, "pairing never saw a settings push"
            assert c.connect_settings["reason"] == "connect"
            character = c.connect_settings["character"]
            assert character
        async with Client.open(hub) as c:
            # A plain token reconnect, with no voice command of any kind.
            await c.hello(device_id, token=token)
            await c.expect("welcome")
            pushed = await c.expect("settings")
            assert pushed["reason"] == "connect"
            assert pushed["character"] == character
