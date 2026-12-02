"""The connection doctor: every check has a verdict, and every fix is safe or says why not.

These tests drive the checks with fakes because the real ones depend on the network, the firewall and
whether a watch happens to be awake — a doctor whose own tests need hardware is not usable in CI.
"""
from __future__ import annotations

import pytest

from hail_hermes import doctor


def checks_by_id(checks):
    return {c["id"]: c for c in checks}


@pytest.fixture()
def wired(monkeypatch):
    """A machine where everything is right: hub up, LAN on, address reachable, rule present."""
    monkeypatch.setattr(doctor, "lan_address", lambda: "192.168.1.50")
    monkeypatch.setattr(doctor, "tcp_open", lambda host, port, timeout=2.0: True)
    monkeypatch.setattr(doctor, "firewall_rule_exists", lambda port: True)
    monkeypatch.setattr(doctor, "hub_status", lambda port=8767, timeout=3.0: None)
    return monkeypatch


STATUS_UP = {"running": True, "port": 8767, "devices": [
    {"name": "WearOS Watch", "kind": "wear", "connected": True},
]}
LAN_ON = {"lan_enabled": True}


def test_a_healthy_machine_reports_no_failures(wired, monkeypatch) -> None:
    # Injected for the same reason as the speech probe: this machine's Windows policy must not decide
    # whether a unit test passes.
    monkeypatch.setattr(doctor, "launcher_blocked", lambda: (False, ""))
    checks = doctor.run_checks(
        status=STATUS_UP,
        settings_reader=lambda _d: LAN_ON,
        # Injected: whether this particular machine happens to have faster-whisper installed is not a
        # fact a unit test should depend on.
        speech_probe=lambda: True,
    )
    assert [c["label"] for c in checks if not c["ok"]] == []


def test_a_dead_hub_is_the_first_thing_named(wired) -> None:
    # status=None means "ask the hub"; the fixture stubs that answer to None, i.e. nothing listening.
    checks = doctor.run_checks(status=None, settings_reader=lambda _d: LAN_ON)
    failed = checks_by_id(checks)["hub"]
    assert not failed["ok"]
    assert "restart" in (failed["fix"] or "")


def test_lan_off_is_called_out_with_its_own_fix(wired) -> None:
    checks = checks_by_id(doctor.run_checks(status=STATUS_UP, settings_reader=lambda _d: {"lan_enabled": False}))
    assert not checks["lan"]["ok"]
    assert "lan_enabled" in (checks["lan"]["fix"] or "")


def test_a_loopback_only_machine_cannot_serve_a_watch(wired) -> None:
    wired.setattr(doctor, "lan_address", lambda: "127.0.0.1")
    checks = checks_by_id(doctor.run_checks(status=STATUS_UP, settings_reader=lambda _d: LAN_ON))
    assert not checks["address"]["ok"]
    assert not checks["port"]["ok"]


def test_an_unreachable_port_points_at_the_firewall(wired) -> None:
    wired.setattr(doctor, "tcp_open", lambda host, port, timeout=2.0: False)
    checks = checks_by_id(doctor.run_checks(status=STATUS_UP, settings_reader=lambda _d: LAN_ON))
    assert not checks["port"]["ok"]
    assert "doctor --fix" in (checks["port"]["fix"] or "")


def test_nothing_paired_is_distinct_from_nothing_connected(wired) -> None:
    status = {"running": True, "devices": [{"name": "WearOS Watch", "kind": "wear", "connected": False}]}
    checks = checks_by_id(doctor.run_checks(status=status, settings_reader=lambda _d: LAN_ON))
    assert checks["paired"]["ok"]          # it has paired before
    assert not checks["connected"]["ok"]   # it just is not connected now


def test_missing_speech_dependency_is_reported_as_the_silent_failure_it_is(wired, monkeypatch) -> None:
    import importlib.util
    real = importlib.util.find_spec

    def fake_find_spec(name, *args, **kwargs):
        if name == "faster_whisper":
            return None
        return real(name, *args, **kwargs)

    monkeypatch.setattr(importlib.util, "find_spec", fake_find_spec)
    checks = checks_by_id(doctor.run_checks(status=STATUS_UP, settings_reader=lambda _d: LAN_ON))
    assert not checks["speech"]["ok"]
    assert "answer nothing" in checks["speech"]["detail"]


def test_loopback_detection() -> None:
    assert doctor.is_loopback("127.0.0.1")
    assert doctor.is_loopback("::1")
    assert not doctor.is_loopback("192.168.1.38")
    assert doctor.is_loopback("")  # nothing usable is treated as unusable


def test_autofix_turns_lan_on_and_says_so(tmp_path, monkeypatch) -> None:
    from hail_hermes.settings import read_settings, update_settings

    update_settings(tmp_path, {"lan_enabled": False})
    monkeypatch.setattr(doctor, "hub_status", lambda port=8767, timeout=3.0: STATUS_UP)
    monkeypatch.setattr(doctor, "firewall_rule_exists", lambda port: True)

    done = doctor.autofix(state_dir=tmp_path)
    assert any("LAN" in line for line in done)
    assert read_settings(tmp_path)["lan_enabled"] is True


def test_autofix_leaves_a_working_setup_alone(tmp_path, monkeypatch) -> None:
    from hail_hermes.settings import update_settings

    update_settings(tmp_path, {"lan_enabled": True})
    monkeypatch.setattr(doctor, "hub_status", lambda port=8767, timeout=3.0: STATUS_UP)
    monkeypatch.setattr(doctor, "firewall_rule_exists", lambda port: True)
    assert doctor.autofix(state_dir=tmp_path) == []


def test_a_firewall_fix_reports_the_elevation_refusal_instead_of_claiming_success(tmp_path, monkeypatch) -> None:
    from hail_hermes.settings import update_settings

    update_settings(tmp_path, {"lan_enabled": True})
    monkeypatch.setattr(doctor, "hub_status", lambda port=8767, timeout=3.0: STATUS_UP)
    monkeypatch.setattr(doctor, "firewall_rule_exists", lambda port: False)
    monkeypatch.setattr(doctor, "add_firewall_rule", lambda port: (False, "requires elevation"))

    done = doctor.autofix(state_dir=tmp_path)
    assert any("not added" in line and "elevation" in line for line in done)
