"""Tests for Desktop-triggered Pocket hub startup."""

from __future__ import annotations

import concurrent.futures
import signal
import subprocess
import threading

import pytest

from hail_hermes import autostart


def test_live_hub_is_not_started_again(tmp_path, monkeypatch):
    monkeypatch.setattr(autostart, "_answers", lambda _path: True)

    def unexpected_start(*_args, **_kwargs):
        raise AssertionError("a live hub must not be started again")

    monkeypatch.setattr(autostart.subprocess, "Popen", unexpected_start)
    assert autostart.ensure_hub(tmp_path) is False


def test_concurrent_callers_start_once(tmp_path, monkeypatch):
    running = threading.Event()
    launches = []

    class FakeProcess:
        pid = 12345

        def poll(self):
            return None

    def start(*args, **kwargs):
        launches.append((args, kwargs))
        running.set()
        return FakeProcess()

    monkeypatch.setattr(autostart, "_answers", lambda _path: running.is_set())
    monkeypatch.setattr(autostart.subprocess, "Popen", start)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: autostart.ensure_hub(tmp_path), range(2)))

    assert sorted(results) == [False, True]
    assert len(launches) == 1
    detach = autostart._popen_detach_kwargs()
    for key, value in detach.items():
        assert launches[0][1][key] == value


def test_hub_argv_prefers_the_hermes_launcher(tmp_path):
    argv = autostart._hub_argv(tmp_path, hermes_cli="/usr/bin/hermes")

    assert argv[0] == "/usr/bin/hermes"
    assert argv[1:3] == ["hail", "--state-dir"]
    assert argv[3:] == [str(tmp_path), "serve", "--host", "127.0.0.1"]


def test_hub_argv_uses_module_when_the_package_name_is_importable(tmp_path):
    argv = autostart._hub_argv(tmp_path, plugin_dir=tmp_path / "hail_hermes", hermes_cli=False)

    assert argv[1:3] == ["-m", "hail_hermes"]
    assert argv[3:] == ["--state-dir", str(tmp_path), "serve", "--host", "127.0.0.1"]


def test_hub_argv_bootstraps_when_hermes_installed_a_hyphenated_plugin_dir(tmp_path):
    plugin_dir = tmp_path / "hail-hermes"

    argv = autostart._hub_argv(tmp_path, plugin_dir=plugin_dir, hermes_cli=False)

    assert argv[1] == "-c"
    assert "spec_from_file_location" in argv[2]
    assert argv[3] == str(plugin_dir)
    assert argv[4] == str(tmp_path)


def test_process_exists_rejects_impossible_pids():
    assert autostart._process_exists(0) is False
    assert autostart._process_exists(-1) is False


def test_start_failure_reports_last_log_line(tmp_path, monkeypatch):
    class FailedProcess:
        pid = 12345

        def poll(self):
            return 1

    def start(*_args, **_kwargs):
        (tmp_path / "hub.log").write_text("first line\nstartup failed\n")
        return FailedProcess()

    monkeypatch.setattr(autostart, "_answers", lambda _path: False)
    monkeypatch.setattr(autostart.subprocess, "Popen", start)

    with pytest.raises(autostart.HubStartError, match="startup failed"):
        autostart.ensure_hub(tmp_path)


def test_unresponsive_previous_process_is_not_replaced(tmp_path, monkeypatch):
    (tmp_path / "autostart.pid").write_text("12345\n")
    monkeypatch.setattr(autostart, "_answers", lambda _path: False)
    monkeypatch.setattr(autostart, "_process_exists", lambda pid: pid == 12345)

    def unexpected_start(*_args, **_kwargs):
        raise AssertionError("an existing process must not be replaced")

    monkeypatch.setattr(autostart.subprocess, "Popen", unexpected_start)

    with pytest.raises(autostart.HubStartError):
        autostart.ensure_hub(tmp_path)


def _fake_hermes_tree(root):
    (root / "hermes_cli").mkdir(parents=True)
    (root / "hermes_cli" / "main.py").write_text("")
    return root


def test_blocked_launcher_falls_back_to_hermes_source(tmp_path, monkeypatch):
    """Smart App Control blocks hermes.exe (WinError 4551); the hub must still start."""
    state = tmp_path / "state"
    state.mkdir()
    root = _fake_hermes_tree(tmp_path / "hermes-agent")
    monkeypatch.delitem(autostart.sys.modules, "hermes_cli", raising=False)
    monkeypatch.setenv("HERMES_DESKTOP_HERMES_ROOT", str(root))
    monkeypatch.setenv("PYTHONPATH", "should-not-leak")
    monkeypatch.setattr(autostart.shutil, "which", lambda _name: r"C:\hermes\bin\hermes.exe")
    launches = []
    started = threading.Event()

    class FakeProcess:
        pid = 4242

        def poll(self):
            return None

    def popen(argv, **kwargs):
        launches.append((argv, kwargs))
        if argv[0].endswith("hermes.exe"):
            raise OSError(4551, "An Application Control policy has blocked this file")
        started.set()
        return FakeProcess()

    monkeypatch.setattr(autostart, "_answers", lambda _path: started.is_set())
    monkeypatch.setattr(autostart.subprocess, "Popen", popen)

    assert autostart.ensure_hub(state) is True
    assert len(launches) == 2
    argv, kwargs = launches[1]
    assert argv[:4] == [autostart.sys.executable, "-m", "hermes_cli.main", "hail"]
    assert argv[4:] == ["--state-dir", str(state), "serve", "--host", "127.0.0.1"]
    assert kwargs["cwd"] == str(root)
    assert "PYTHONPATH" not in kwargs["env"]
    assert "running hermes_cli from" in (state / "hub.log").read_text()
    assert (state / "autostart.pid").read_text().strip() == "4242"


def test_blocked_launcher_without_hermes_source_reports_the_error(tmp_path, monkeypatch):
    monkeypatch.delitem(autostart.sys.modules, "hermes_cli", raising=False)
    monkeypatch.delenv("HERMES_DESKTOP_HERMES_ROOT", raising=False)
    monkeypatch.setattr(autostart.shutil, "which", lambda _name: "/opt/hermes")
    monkeypatch.setattr(autostart, "_answers", lambda _path: False)

    def popen(argv, **_kwargs):
        raise OSError(4551, "An Application Control policy has blocked this file")

    monkeypatch.setattr(autostart.subprocess, "Popen", popen)

    with pytest.raises(autostart.HubStartError, match="Application Control"):
        autostart.ensure_hub(tmp_path)


def _answer(argv, stdout="", stderr=""):
    return subprocess.CompletedProcess(argv, 0, stdout, stderr)


def test_listener_pid_uses_lsof_on_macos(monkeypatch):
    # macOS has no `ss`; asking for it returned nothing and restart forgot the hub was there.
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        return _answer(argv, stdout="4321\n")

    monkeypatch.setattr(autostart.sys, "platform", "darwin")
    monkeypatch.setattr(autostart.subprocess, "run", fake_run)

    assert autostart._listener_pid(8767) == 4321
    assert calls == [["lsof", "-nP", "-iTCP:8767", "-sTCP:LISTEN", "-t"]]


def test_listener_pid_keeps_ss_on_linux(monkeypatch):
    line = 'LISTEN 0 128 0.0.0.0:8767 0.0.0.0:* users:(("python3",pid=777,fd=7))\n'
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        return _answer(argv, stdout=line)

    monkeypatch.setattr(autostart.sys, "platform", "linux")
    monkeypatch.setattr(autostart.subprocess, "run", fake_run)

    assert autostart._listener_pid(8767) == 777
    assert calls[0] == ["ss", "-ltnp"]


def test_listener_pid_keeps_netstat_on_windows(monkeypatch):
    line = "  TCP    0.0.0.0:8767           0.0.0.0:0              LISTENING       5150\n"

    monkeypatch.setattr(autostart.sys, "platform", "win32")
    monkeypatch.setattr(autostart.subprocess, "run", lambda argv, **kwargs: _answer(argv, stdout=line))

    assert autostart._listener_pid(8767) == 5150


def test_windows_command_line_falls_back_to_powershell(monkeypatch):
    # `wmic` is gone from recent Windows builds, so the second probe has to carry it.
    probes = []

    def fake_run(argv, **kwargs):
        probes.append(list(argv))
        if argv[0] == "wmic":
            raise OSError("not found")
        return _answer(argv, stdout='"C:\\hermes\\bin\\hermes.EXE" hail --state-dir x serve\n')

    monkeypatch.setattr(autostart.sys, "platform", "win32")
    monkeypatch.setattr(autostart.subprocess, "run", fake_run)

    assert "hail" in autostart._process_command(99)
    assert [probe[0] for probe in probes] == ["wmic", "powershell"]


def test_macos_command_line_comes_from_ps(monkeypatch):
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(list(argv))
        return _answer(argv, stdout="/usr/bin/python3 -m hail_hermes serve\n")

    monkeypatch.setattr(autostart.sys, "platform", "darwin")
    monkeypatch.setattr(autostart.subprocess, "run", fake_run)

    assert autostart._process_command(99) == "/usr/bin/python3 -m hail_hermes serve"
    assert calls == [["ps", "-o", "command=", "-p", "99"]]


def _fake_proc_root(tmp_path, pid, cmdline):
    """A /proc-shaped scratch tree holding one process's command line."""
    directory = tmp_path / "proc" / str(pid)
    directory.mkdir(parents=True)
    (directory / "cmdline").write_bytes(cmdline)
    return tmp_path / "proc"


def _restart_fixture(tmp_path, monkeypatch, *, recorded, listener, cmdline):
    state = tmp_path / "state"
    state.mkdir()
    if recorded is not None:
        (state / "autostart.pid").write_text(f"{recorded}\n")
    monkeypatch.setattr(autostart.sys, "platform", "linux")
    monkeypatch.setattr(autostart, "_PROC_ROOT", _fake_proc_root(tmp_path, recorded or listener, cmdline))
    monkeypatch.setattr(autostart, "_process_exists", lambda pid: True)
    monkeypatch.setattr(autostart, "_listener_pid", lambda port: listener)
    kills = []
    monkeypatch.setattr(autostart.os, "kill", lambda pid, sig: kills.append((pid, sig)))
    ensured = []
    monkeypatch.setattr(
        autostart, "ensure_hub", lambda state_dir, timeout=30.0: ensured.append(state_dir) or False
    )
    return state, kills, ensured


def test_restart_refuses_a_recorded_pid_that_is_not_the_hub(tmp_path, monkeypatch):
    # Pids are recycled: that number can be somebody's editor by now, and killing it is unforgivable.
    state, kills, ensured = _restart_fixture(
        tmp_path, monkeypatch, recorded=4242, listener=None,
        cmdline=b"/usr/bin/vim\x00notes.txt\x00",
    )

    result = autostart.restart_hub(state)

    assert kills == []
    assert result["stopped"] is False
    assert result["pid"] is None
    assert "4242" in str(result.get("note", ""))
    assert ensured, "the hub is still started; only the kill is refused"


def test_restart_refuses_a_port_listener_that_is_not_the_hub(tmp_path, monkeypatch):
    state, kills, _ensured = _restart_fixture(
        tmp_path, monkeypatch, recorded=None, listener=5353,
        cmdline=b"/usr/bin/node\x00server.js\x00",
    )

    result = autostart.restart_hub(state)

    assert kills == []
    assert result["stopped"] is False
    assert "5353" in str(result.get("note", ""))


def test_restart_stops_a_confirmed_hub_pid(tmp_path, monkeypatch):
    state, kills, _ensured = _restart_fixture(
        tmp_path, monkeypatch, recorded=4242, listener=None,
        cmdline=b"/usr/bin/python3\x00-m\x00hail_hermes\x00serve\x00",
    )

    result = autostart.restart_hub(state)

    assert kills == [(4242, signal.SIGTERM)]
    assert result["stopped"] is True
    assert result["pid"] == 4242
    assert "note" not in result



@pytest.mark.parametrize("command, is_hub", [
    ("/usr/bin/python3 /home/u/.local/bin/hermes hail --state-dir /x serve --lan", True),
    (r"C:\Users\u\AppData\Local\hermes\bin\hermes.EXE hail --state-dir C:\x serve --host 127.0.0.1", True),
    ("/usr/bin/python3 -m hail_hermes --state-dir /x serve", True),
    ("/usr/bin/python3 -m http.server 8767", False),
    ("/usr/lib/firefox/firefox", False),
    ("", False),
    # Mentions the plugin but is not a running hub: none of these may ever be killed.
    ("/usr/bin/python3 -m hail_hermes doctor", False),
    ("vim /src/hail-hermes/plugin/hail_hermes/hub.py", False),
    ("/usr/bin/hermes hail doctor", False),
    ("grep hail serve notes.txt", False),
    ("/usr/bin/python3 -c import sys; sys.argv = ['hail_hermes', '--state-dir', d, 'serve']", True),
    # The installed `hermes` launcher: `python -I -c <script that imports hermes_cli> hail … serve`.
    ("/opt/py/bin/python3 -I -c import os, sys\nfrom hermes_cli.main import main\nsys.exit(main())"
     " hail --state-dir /x serve --host 127.0.0.1", True),
    ("/opt/py/bin/python3 -I -c from hermes_cli.main import main hail doctor", False),
    ("/opt/py/bin/python3 -c print(1) hail --state-dir /x serve", False),
    ("/usr/bin/hermes hail notes serve", False),
])
def test_the_hub_is_recognised_however_it_was_launched(monkeypatch, command, is_hub):
    # The launcher form never names the module; refusing it would make restart unable to stop a real hub.
    monkeypatch.setattr(autostart, "_process_command", lambda pid: command)
    assert autostart._is_hub_process(1234) is is_hub


def test_a_hub_for_another_profile_is_not_ours_to_stop():
    command = "/usr/bin/hermes hail --state-dir /home/u/.hermes/profiles/work/hail-hermes serve"
    assert autostart.looks_like_hub(command) is True
    assert autostart.looks_like_hub(command, "/home/u/.hermes/profiles/work/hail-hermes") is True
    assert autostart.looks_like_hub(command, "/home/u/.hermes/hail-hermes") is False
