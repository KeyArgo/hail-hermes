"""The pairing commands a person actually types, with no hub and no watch.

Two failures this holds down: `pair invite` raised straight out of the command when the hub was stopped
(traceback instead of a sentence), and `pair approve` with no code crashed with a TypeError deep in the
client instead of saying what to type.
"""
from __future__ import annotations

import argparse

from hail_hermes import cli
from hail_hermes import control
from hail_hermes import doctor as doctor_api


def _args(tmp_path, pair_cmd: str, identifier=None) -> argparse.Namespace:
    return argparse.Namespace(
        pocket_cmd="pair", pair_cmd=pair_cmd, identifier=identifier, state_dir=str(tmp_path),
    )


def test_pair_invite_reports_a_stopped_hub_without_a_traceback(tmp_path, monkeypatch, capsys) -> None:
    class DeadHub:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def pair_list(self):
            raise control.HubUnavailable("Hail Hermes hub is not running")

    monkeypatch.setattr(doctor_api, "lan_address", lambda: "192.168.1.50")
    monkeypatch.setattr(control, "ControlClient", DeadHub)

    assert cli.dispatch(_args(tmp_path, "invite")) == 1
    err = capsys.readouterr().err
    assert "error: Hail Hermes hub is not running" in err, "the same friendly line the other commands print"


def test_pair_approve_without_a_code_prints_usage(tmp_path, capsys) -> None:
    args = _args(tmp_path, "approve", identifier=None)

    assert cli.dispatch(args) == 2
    captured = capsys.readouterr()
    assert "usage: hermes hail pair approve" in captured.err


def test_pair_approve_with_a_code_still_works(tmp_path, monkeypatch, capsys) -> None:
    class LiveHub:
        def __init__(self, *_args, **_kwargs) -> None:
            pass

        def pair_decide(self, decision, identifier):
            assert decision == "approve" and identifier == "1234"
            return {"device_id": "watch-1"}

    monkeypatch.setattr(control, "ControlClient", LiveHub)

    assert cli.dispatch(_args(tmp_path, "approve", identifier="1234")) == 0
    assert "approved pairing for watch-1" in capsys.readouterr().out
