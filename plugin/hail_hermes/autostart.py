"""Start a local Hail Hermes hub when the Desktop pane needs one."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Sequence

from .protocol import DEFAULT_PORT

from . import filelock
from .control import ControlClient
from .store import Store, atomic_write, ensure_owner_only


class HubStartError(RuntimeError):
    """The hub did not answer its control channel during startup."""


def _popen_detach_kwargs() -> dict[str, int]:
    """Per-platform kwargs so spawned hubs survive their parent (POSIX session / Windows group)."""
    if os.name == "nt":
        # No console window: a user closing one would kill the hub.
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
    return {"start_new_session": True}


def _answers(state_dir: Path) -> bool:
    """Check the live snapshot and authenticate to its control channel."""
    try:
        client = ControlClient(state_dir, timeout=0.25)
        if not client.live():
            return False
        client.call("devices")
        return True
    except Exception:
        return False


def _last_log_line(path: Path) -> str:
    try:
        with path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 8192))
            lines = handle.read().decode("utf-8", errors="replace").splitlines()
        return next((line.strip() for line in reversed(lines) if line.strip()), "")
    except OSError:
        return ""


def _process_exists(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        # os.kill(pid, 0) is not a harmless probe on Windows: it raises
        # OSError WinError 87 for a pid the caller does not own. Ask the kernel.
        import ctypes

        process_query_limited_information = 0x1000
        still_active = 259
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return code.value == still_active
            return True
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _hub_argv(
    directory: Path,
    plugin_dir: Path | None = None,
    hermes_cli: str | bool | None = None,
) -> list[str]:
    """Build the command that starts a hub.

    Prefer the ``hermes`` launcher: the hub imports Hermes' own speech tooling
    (``tools.tts_tool``, ``hermes_cli``), and only the launcher puts those on
    sys.path. Started any other way voice replies fail with ``tts_failed``.

    Fallbacks, for a Hermes that has no launcher on PATH: a pip-installed
    package runs as ``python -m hail_hermes``; Hermes itself loads plugins from
    a hyphenated directory (``hail-hermes``), where that module name does not
    exist, so load this file's own package by path instead.
    """
    # Honour the LAN setting: restarting used to come back loopback-only, so the watch lost
    # the computer and every restart looked like a failure of the restart.
    try:
        from .settings import read_settings

        _lan = bool((read_settings(directory) or {}).get("lan_enabled"))
    except Exception:
        _lan = False
    _bind = ["--lan"] if _lan else ["--host", "127.0.0.1"]
    args = ["--state-dir", str(directory), "serve", *_bind]
    cli = shutil.which("hermes") if hermes_cli is None else hermes_cli
    if cli:
        return [str(cli), "hail", *args]
    plugin_dir = Path(plugin_dir) if plugin_dir is not None else Path(__file__).resolve().parent
    if plugin_dir.name == "hail_hermes":
        # Source or pip-installed layout: the module name exists as-is.
        return [sys.executable, "-m", "hail_hermes", *args]
    bootstrap = "\n".join([
        "import importlib.util, sys",
        "plugin, directory, lan = sys.argv[1], sys.argv[2], sys.argv[3] == '1'",
        "spec = importlib.util.spec_from_file_location(",
        "    'hail_hermes', plugin + '/__init__.py', submodule_search_locations=[plugin])",
        "module = importlib.util.module_from_spec(spec)",
        "sys.modules['hail_hermes'] = module",
        "spec.loader.exec_module(module)",
        "sys.argv = ['hail_hermes', '--state-dir', directory, 'serve'] + (['--lan'] if lan else ['--host', '127.0.0.1'])",
        "from hail_hermes.cli import main",
        "raise SystemExit(main())",
    ])
    return [sys.executable, "-c", bootstrap, str(plugin_dir), str(directory), "1" if _lan else "0"]


def _hermes_source_root() -> Path | None:
    """The Hermes source tree this process runs from, if any.

    Inside the gateway ``hermes_cli`` is already imported; Hermes Desktop also
    names the tree in ``HERMES_DESKTOP_HERMES_ROOT``.
    """
    module = sys.modules.get("hermes_cli")
    origin = getattr(module, "__file__", None) if module is not None else None
    candidates = []
    if origin:
        candidates.append(Path(origin).resolve().parent.parent)
    env_root = os.environ.get("HERMES_DESKTOP_HERMES_ROOT")
    if env_root:
        candidates.append(Path(env_root))
    for root in candidates:
        if (root / "hermes_cli" / "main.py").is_file():
            return root
    return None


def _source_fallback(argv: Sequence[str]) -> tuple[list[str], Path] | None:
    """Run ``hermes hail …`` without the launcher executable.

    The ``hermes`` launcher only puts the Hermes source tree on sys.path and
    calls ``hermes_cli.main`` — the same thing ``python -m hermes_cli.main``
    does from that tree, which is how Hermes Desktop runs its own gateway.
    Used when the launcher cannot be executed: Windows Smart App Control
    blocks the unsigned ``hermes.exe`` (WinError 4551), and a hub started any
    other way loses Hermes' speech tools.
    """
    if len(argv) < 2 or argv[1] != "hail":
        return None
    root = _hermes_source_root()
    if root is None:
        return None
    return [sys.executable, "-m", "hermes_cli.main", *argv[1:]], root


def ensure_hub(
    state_dir: str | Path | None,
    *,
    command: Sequence[str] | None = None,
    timeout: float = 30.0,
) -> bool:
    """Ensure a hub answers and return whether this call started it.

    The optional command is intended for tests. No process is terminated here:
    if an earlier auto-started process is still alive but unresponsive, retrying
    reports a failure rather than starting another process alongside it.
    """
    store = Store(state_dir)
    directory = store.dir
    lock_path = directory / "autostart.lock"
    pid_path = directory / "autostart.pid"
    log_path = directory / "hub.log"
    # Created owner-only before anything opens it in append mode, which would use the umask.
    ensure_owner_only(log_path)

    with lock_path.open("a+") as lock:
        filelock.lock(lock)
        try:
            if _answers(directory):
                return False

            # An unresponsive process recorded by an earlier attempt may still
            # finish starting. Do not launch a second hub while it is alive.
            try:
                previous_pid = int(pid_path.read_text().strip())
            except (OSError, ValueError):
                previous_pid = 0

            if previous_pid and _process_exists(previous_pid):
                raise HubStartError(
                    _last_log_line(log_path)
                    or "The previously started Hail Hermes hub is not responding."
                )

            argv = list(command) if command is not None else _hub_argv(directory)
            env = os.environ.copy()
            env["HERMES_POCKET_AUTOSTART"] = "1"
            def _launch(args: Sequence[str], cwd: Path | None, child_env: dict[str, str]):
                with log_path.open("ab") as log:
                    return subprocess.Popen(
                        list(args),
                        stdin=subprocess.DEVNULL,
                        stdout=log,
                        stderr=log,
                        cwd=str(cwd) if cwd is not None else None,
                        **_popen_detach_kwargs(),
                        env=child_env,
                    )

            try:
                try:
                    process = _launch(argv, None, env)
                except OSError as launcher_error:
                    fallback = _source_fallback(argv) if command is None else None
                    if fallback is None:
                        raise
                    source_argv, root = fallback
                    source_env = dict(env)
                    # Same as the launcher: a stray PYTHONPATH/PYTHONHOME must not
                    # shadow the Hermes tree.
                    source_env.pop("PYTHONPATH", None)
                    source_env.pop("PYTHONHOME", None)
                    with log_path.open("ab") as log:
                        log.write(
                            f"hail-hermes: launcher {argv[0]} could not start "
                            f"({launcher_error}); running hermes_cli from {root}\n".encode(
                                "utf-8", errors="replace"
                            )
                        )
                    process = _launch(source_argv, root, source_env)
                atomic_write(pid_path, f"{process.pid}\n")
            except OSError as exc:
                raise HubStartError(
                    _last_log_line(log_path) or str(exc)
                ) from exc

            deadline = time.monotonic() + max(0.0, timeout)
            while True:
                if _answers(directory):
                    return True
                if process.poll() is not None or time.monotonic() >= deadline:
                    break
                time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))

            raise HubStartError(
                _last_log_line(log_path)
                or "Hail Hermes hub did not answer its control channel."
            )
        finally:
            filelock.unlock(lock)


# Where Linux keeps per-process detail. A module attribute rather than a literal so a test can point it
# at a scratch directory instead of needing a real hub process.
_PROC_ROOT = Path("/proc")


def _run_probe(argv: list[str]) -> str:
    """Run a short read-only probe and return its stdout, or "" when it cannot run."""
    try:
        from .audio import child_env

        # Probes read process tables; they have no use for the app's API keys.
        out = subprocess.run(argv, capture_output=True, text=True, timeout=20, env=child_env())
    except (OSError, subprocess.SubprocessError):
        return ""
    return (out.stdout or "").strip()


def _process_command(pid: int) -> str:
    """The command line of a running process, or "" when it cannot be read.

    Windows has no /proc and no `ps`, and `wmic` is missing on recent builds, so both Windows probes are
    tried. macOS and other POSIX systems answer through `ps -o command=`.
    """
    if pid <= 0:
        return ""
    if sys.platform == "win32":
        for argv in (
            ["wmic", "process", "where", f"processid={pid}", "get", "commandline"],
            ["powershell", "-NoProfile", "-Command",
             f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"],
        ):
            lines = [line.strip() for line in _run_probe(argv).splitlines()
                     if line.strip() and line.strip() != "CommandLine"]
            if lines:
                return " ".join(lines)
        return ""
    if sys.platform == "darwin":
        return _run_probe(["ps", "-o", "command=", "-p", str(pid)])
    try:
        raw = (_PROC_ROOT / str(pid) / "cmdline").read_bytes()
    except OSError:
        return _run_probe(["ps", "-o", "command=", "-p", str(pid)])
    return raw.replace(b"\x00", b" ").decode("utf-8", errors="replace").strip()


def _is_hub_process(pid: int, state_dir: Path | None = None) -> bool:
    """Is this pid really Hail Hermes? Nothing is killed until this says yes.

    The recorded pid — or whoever holds the port — may belong to an unrelated program by now, because
    pids are recycled. Taking that program down is a far worse outcome than leaving a stale hub alone.
    """
    return looks_like_hub(_process_command(pid), state_dir)


def looks_like_hub(command: str, state_dir: str | Path | None = None) -> bool:
    """Is this command line a Hail Hermes hub — and, when ``state_dir`` is given, this one?

    Strict on purpose: whatever it accepts may be killed. A command only counts when it runs the
    `serve` command, through either the module (`python -m hail_hermes … serve`, or the plugin-dir
    fallback that sets argv to `['hail_hermes', …, 'serve']`) or the launcher (`hermes hail … serve`).
    An editor with a plugin file open, `hermes hail doctor`, or `grep hail serve` is not a hub. A hub
    that names a different `--state-dir` belongs to another profile and is not ours to stop.
    """
    tokens = [token.strip("'\"[](),") for token in command.lower().split()]
    tokens = [token for token in tokens if token]
    if "serve" not in tokens:
        return False
    serve_at = tokens.index("serve")
    by_module = "hail_hermes" in tokens[:serve_at]
    by_launcher = False
    if "hail" in tokens[:serve_at]:
        hail_at = tokens.index("hail")
        program = tokens[hail_at - 1].replace("\\", "/").rsplit("/", 1)[-1] if hail_at else ""
        # The installed `hermes` is often a `python -I -c <launcher script> hail … serve`, so the word
        # before `hail` is the end of that script; the script itself names `hermes_cli`.
        launcher = program in ("hermes", "hermes.exe") or any("hermes_cli" in t for t in tokens[:hail_at])
        between = tokens[hail_at + 1:serve_at]
        options_only = True
        i = 0
        while i < len(between):
            if between[i] == "--state-dir":
                i += 2
            elif between[i].startswith("-"):
                i += 1
            else:
                options_only = False
                break
        by_launcher = launcher and options_only
    if not (by_module or by_launcher):
        return False
    if state_dir is not None and "--state-dir" in tokens:
        at = tokens.index("--state-dir")
        named = tokens[at + 1] if at + 1 < len(tokens) else ""
        wanted = os.path.normcase(os.path.normpath(str(state_dir))).lower()
        if os.path.normcase(os.path.normpath(named)).lower() != wanted:
            return False
    return True


def _listener_pid(port: int) -> int | None:
    """Whoever is listening on the hub port, whatever started it."""
    try:
        if sys.platform == "win32":
            out = _run_probe(["netstat", "-ano"])
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[1].endswith(f":{port}") and "LISTENING" in line:
                    return int(parts[-1])
        elif sys.platform == "darwin":
            # macOS ships no `ss`; lsof with -t prints bare pids, one per line.
            for line in _run_probe(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"]).splitlines():
                if line.strip().isdigit():
                    return int(line.strip())
        else:
            out = _run_probe(["ss", "-ltnp"])
            for line in out.splitlines():
                if f":{port} " in line and "pid=" in line:
                    return int(line.split("pid=")[1].split(",")[0])
    except Exception:
        return None
    return None


def restart_hub(state_dir: str | Path | None, *, timeout: float = 30.0) -> dict[str, object]:
    """Stop the hub on the current machine and start a fresh one.

    This exists because "how do I restart it?" was a real question twice, and the honest
    answer was a netstat/taskkill dance. Returns what actually happened so a caller can
    print it instead of guessing.
    """
    import subprocess
    import sys
    import time as _time

    directory = Store(state_dir).dir
    pid_path = directory / "autostart.pid"
    stopped = False
    refused: list[str] = []
    try:
        recorded = int(pid_path.read_text().strip())
    except Exception:
        recorded = None
    candidates: list[int] = []
    if recorded and _process_exists(recorded):
        candidates.append(recorded)
    # A hub started from a shortcut or from `hermes hail serve` never writes autostart.pid,
    # which is why `hermes hail restart` used to report stopped=false and change nothing.
    listener = _listener_pid(DEFAULT_PORT)
    if listener and listener not in candidates and _process_exists(listener):
        candidates.append(listener)
    pid: int | None = None
    for candidate in candidates:
        if _is_hub_process(candidate, directory):
            pid = candidate
            break
        # A recycled pid belongs to somebody else now. Killing it would take down an unrelated program;
        # saying so is the honest outcome.
        refused.append(f"left pid {candidate} alone: it is not a Hail Hermes process")
    if pid:
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/F", "/PID", str(pid)],
                               capture_output=True, timeout=20)
            else:
                os.kill(pid, 15)
            stopped = True
        except Exception:
            stopped = False
    deadline = _time.monotonic() + 15.0
    while _time.monotonic() < deadline and _answers(directory):
        _time.sleep(0.3)
    try:
        pid_path.unlink(missing_ok=True)
    except Exception:
        pass
    started = ensure_hub(state_dir, timeout=timeout)
    result: dict[str, object] = {
        "stopped": stopped, "pid": pid, "started": started, "answers": _answers(directory),
    }
    if refused:
        result["note"] = "; ".join(refused)
    return result
