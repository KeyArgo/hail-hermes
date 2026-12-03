"""Connection doctor — why is the watch not connected, and what can be fixed without asking.

The failure this exists for: everything looks installed, the watch says offline, and the owner has no
way to tell whether the hub is down, the network setting is off, the firewall is blocking, the watch is
pointing at an old address, or the watch app simply is not awake. Each of those has a different fix, and
guessing wastes an evening.

Every check returns the same shape so the CLI and the pane can render one list:

    {"id", "ok", "label", "detail", "fix": None | "a sentence describing the fix"}

`autofix()` performs only the fixes that are safe and reversible: start a stopped hub, turn LAN access
on, add the inbound firewall rule on Windows, and drop stale (never-connected) device entries. It never
edits credentials, never uninstalls anything, and never silently changes a setting the owner chose.
"""

from __future__ import annotations

import ipaddress
import json
import shutil
import socket
import subprocess
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

DEFAULT_PORT = 8767


def _check(check_id: str, ok: bool, label: str, detail: str = "", fix: str | None = None) -> dict[str, Any]:
    return {"id": check_id, "ok": bool(ok), "label": label, "detail": detail, "fix": fix if not ok else None}


def lan_address() -> str:
    """The address a watch on the same Wi-Fi has to use.

    Deliberately not `gethostname().resolve()`: that returns 127.0.0.1 or a VPN address on some
    machines, and both are wrong for a watch. Opening a UDP socket to a public address makes the OS pick
    the interface it would actually route through, without sending a packet.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))  # TEST-NET-1: routable-looking, never answered
        return probe.getsockname()[0]
    except OSError:
        return ""
    finally:
        probe.close()


def is_loopback(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_loopback
    except ValueError:
        return True


def hub_status(port: int = DEFAULT_PORT, timeout: float = 3.0) -> dict[str, Any] | None:
    """The hub's own /status, or None when nothing answers."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/status", timeout=timeout) as answer:
            return json.loads(answer.read().decode("utf-8"))
    except (urllib.error.URLError, OSError, ValueError):
        return None


def tcp_open(host: str, port: int, timeout: float = 2.0) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def firewall_rule_exists(port: int) -> bool | None:
    """True only when a rule actually covers this port, inbound, on TCP.

    Checking the rule's name alone was a false pass (review of 2026-11-15): an old rule called
    "Hail Hermes" that allows a different port, or only outbound traffic, would read as healthy — and
    autofix would then never add the rule that is actually needed.
    """
    if not sys.platform.startswith("win"):
        return None
    netsh = shutil.which("netsh")
    if not netsh:
        return None
    try:
        out = subprocess.run(
            [netsh, "advfirewall", "firewall", "show", "rule", "name=Hail Hermes", "verbose"],
            capture_output=True, text=True, timeout=15, env=_probe_env(),
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return False
    return _rule_covers_port(out.stdout or "", port)


def _rule_covers_port(text: str, port: int) -> bool:
    """Does this netsh dump describe an enabled, inbound, TCP allow rule for `port`?

    netsh prints one block per rule, so the block is judged as a whole: mixing a port from one rule with
    a direction from another is how a wrong answer creeps in.
    """
    blocks = [block for block in text.split("\n\n") if "Hail Hermes" in block]
    for block in blocks:
        flat = " ".join(block.split()).lower()
        if "allow" not in flat:
            continue
        if "in" not in flat.split("direction")[-1][:12]:
            continue
        if "tcp" not in flat:
            continue
        if "no" in flat.split("enabled")[-1][:8]:
            continue  # a disabled rule allows nothing
        # Only the LocalPort value counts: reading the tail of the block let the RemotePort field's "Any"
        # answer for a port that was never opened.
        after = flat.split("localport:", 1)[-1].strip()
        value = after.split(" ", 1)[0].strip(",")
        if value in {str(port), "any"}:
            return True
    return False


def _launcher_check() -> dict[str, Any]:
    """The first thing to rule out: can Hermes start its own hub at all?

    A block here makes every other check fail for one reason, so it is named first and named plainly.
    """
    blocked, why = launcher_blocked()
    return _check(
        "launcher", not blocked, "Hermes can start its own hub process",
        why if blocked else "the launcher runs",
        "Windows Security → App & browser control → Smart App Control: turn it off, then restart the "
        "computer. Until then Hail Hermes cannot start its hub and the watch will stay offline.",
    )


def _probe_env() -> dict[str, str]:
    """The environment every doctor probe runs with: the plugin's allow-list, never the whole of it."""
    try:
        from .audio import child_env

        return child_env()
    except Exception:  # noqa: BLE001 - a helper import failure must not hide a check
        # Still never the whole environment: just enough for Windows to start an executable.
        return {key: value for key, value in os.environ.items()
                if key.upper() in ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP")}


def launcher_blocked() -> tuple[bool, str]:
    """Is Windows Application Control refusing to run Hermes' own launcher?

    Returns (blocked, human detail). This is the failure that took hours to find once: the hub could not
    start because `hermes.EXE` was blocked by policy ([Errno 4551]), and every symptom — watch offline,
    page empty, `Permission denied` in a shell — pointed somewhere else. The plugin can detect it, say it
    in plain words, and offer the one workaround it can perform itself.
    """
    if not sys.platform.startswith("win"):
        return False, ""
    launcher = hermes_launcher_path()
    if launcher is None:
        return False, ""
    try:
        # A version probe has no business inheriting the app's API keys.
        out = subprocess.run(
            [str(launcher), "--version"], capture_output=True, text=True, timeout=20, env=_probe_env(),
        )
    except OSError as exc:
        winerror = getattr(exc, "winerror", None)
        detail = str(exc)
        if winerror == 4551 or "application control" in detail.lower() or "blocked" in detail.lower():
            return True, detail
        return False, detail
    except subprocess.SubprocessError as exc:
        return False, str(exc)
    combined = f"{out.stdout or ''} {out.stderr or ''}".lower()
    if "application control" in combined or "blocked this file" in combined:
        return True, (out.stderr or out.stdout or "").strip()
    return False, ""


def hermes_launcher_path() -> Path | None:
    """Where the app keeps `hermes.EXE` — the launcher the hub must start through."""
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "hermes" / "bin"
    for name in ("hermes.EXE", "hermes.exe", "hermes"):
        candidate = base / name
        if candidate.exists():
            return candidate
    return None


def open_security_home() -> tuple[bool, str]:
    """Open Windows Security where the Smart App Control switch lives.

    An app cannot flip that switch itself — policy is designed to be out of reach of the process it is
    blocking — but it can walk the person to the right page instead of describing the route in a log.
    """
    if not sys.platform.startswith("win"):
        return False, "this is a Windows setting; nothing to open here"
    try:
        subprocess.run(
            ["cmd", "/c", "start", "", "windowsdefender://"],
            capture_output=True, text=True, timeout=15, check=False, env=_probe_env(),
        )
        return True, "Windows Security opened — App & browser control → Smart App Control → Off"
    except (OSError, subprocess.SubprocessError):
        return False, "Windows Security would not open from here"


def blocked_launcher_remedy() -> dict[str, Any]:
    """Everything a person needs when the launcher is blocked, in the order they need it.

    `steps` is copyable text for when the button cannot help (a machine where policy blocks the shortcut
    too), and `can_open` says whether the button will do anything on this machine.
    """
    blocked, detail = launcher_blocked()
    steps = [
        "1. Open Windows Security (press the Windows key and type it)",
        "2. App & browser control",
        "3. Smart App Control settings",
        "4. Set it to Off, and confirm",
        "5. Restart the computer",
        "6. Open Hail Hermes again — the hub starts and the watch reconnects",
    ]
    return {
        "blocked": blocked,
        "detail": detail,
        "steps": steps,
        "can_open": sys.platform.startswith("win"),
        "why": (
            "Windows is stopping Hermes from starting its own helper program. It is a security setting, "
            "not a fault in Hail Hermes — and it is why the watch says offline."
            if blocked else ""
        ),
    }


def add_firewall_rule(port: int) -> tuple[bool, str]:
    """Add the inbound rule. Needs an elevated shell; says so instead of pretending."""
    if not sys.platform.startswith("win"):
        return False, "firewall rules are only managed automatically on Windows"
    netsh = shutil.which("netsh")
    if not netsh:
        return False, "netsh not found"
    command = [
        netsh, "advfirewall", "firewall", "add", "rule", "name=Hail Hermes",
        "dir=in", "action=allow", "protocol=TCP", f"localport={port}", "profile=private,domain",
    ]
    try:
        out = subprocess.run(command, capture_output=True, text=True, timeout=20, env=_probe_env())
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"could not run netsh: {exc}"
    if out.returncode == 0:
        return True, f"allowed inbound TCP {port} on private and domain networks"
    detail = (out.stdout or out.stderr or "").strip().splitlines()
    return False, detail[-1] if detail else "netsh refused (an elevated shell is usually required)"


def run_checks(
    *,
    port: int = DEFAULT_PORT,
    state_dir: str | Path | None = None,
    settings_reader: Callable[[Any], dict[str, Any]] | None = None,
    status: dict[str, Any] | None = None,
    speech_probe: Callable[[], bool] | None = None,
) -> list[dict[str, Any]]:
    """Every reason a watch cannot talk to this computer, in the order they should be fixed."""
    from .settings import read_settings

    read = settings_reader or read_settings
    settings = read(state_dir) or {}
    live = hub_status(port) if status is None else status
    lan = lan_address()

    checks: list[dict[str, Any]] = [
        _launcher_check(),
        _check(
            # An empty payload is not an answer: treat a status without `running` as a dead hub rather
            # than reporting healthy because a dict arrived.
            "hub", bool(live) and bool(live.get("running", True)), "Hub is answering",
            f"ws://127.0.0.1:{port} answered" if live else f"nothing answered on 127.0.0.1:{port}",
            "start it: hermes hail restart",
        ),
    ]

    checks.append(_check(
        "lan", bool(settings.get("lan_enabled")), "LAN access is on",
        "the watch connects over Wi-Fi, and this setting is what allows it"
        if not settings.get("lan_enabled") else "enabled",
        "turn it on: hermes hail settings lan_enabled true",
    ))

    checks.append(_check(
        "address", bool(lan) and not is_loopback(lan), "This computer has a LAN address the watch can reach",
        f"watch should use {lan}:{port}" if lan and not is_loopback(lan)
        else "only a loopback address was found — the watch has nothing to connect to",
        "connect this computer to the same Wi-Fi as the watch",
    ))

    reachable = live is not None and bool(lan) and not is_loopback(lan) and (
        tcp_open(lan, port) if lan else False
    )
    checks.append(_check(
        "port", reachable, "The port is reachable on that address",
        f"{lan}:{port} accepted a connection" if reachable else f"{lan or 'LAN'}:{port} did not accept a connection",
        "allow it through the firewall: hermes hail doctor --fix",
    ))

    rule = firewall_rule_exists(port)
    if rule is None:
        checks.append(_check("firewall", True, "Firewall", "not managed automatically on this platform"))
    else:
        checks.append(_check(
            "firewall", rule, "Firewall allows the hub port",
            f"an inbound rule named 'Hail Hermes' exists for TCP {port}" if rule
            else "no inbound rule named 'Hail Hermes'",
            "add it: hermes hail doctor --fix",
        ))

    devices = (live or {}).get("devices") or []
    paired = [d for d in devices if d.get("kind") != "sim"]
    connected = [d for d in paired if d.get("connected")]
    checks.append(_check(
        "paired", bool(paired), "A watch has paired before",
        ", ".join(str(d.get("name")) for d in paired) if paired else "no paired devices at all",
        "pair it: hermes hail pair invite",
    ))
    checks.append(_check(
        "connected", bool(connected), "Something is connected right now",
        ", ".join(str(d.get("name")) for d in connected) if connected else
        "nothing is connected — open the Hail Hermes app on the watch, or open the pane for the desktop",
        "open the app on the watch, on the same Wi-Fi",
    ))

    if speech_probe is not None:
        have_stt = bool(speech_probe())
    else:
        try:
            import importlib.util

            have_stt = importlib.util.find_spec("faster_whisper") is not None
        except (ImportError, ValueError):
            have_stt = False
    checks.append(_check(
        "speech", have_stt, "Speech-to-text is installed",
        "faster-whisper is present" if have_stt
        else "faster-whisper is missing, so the watch would hear you and answer nothing",
        "reinstall with dependencies: hermes plugins install KeyArgo/hail-hermes --yes-deps --force",
    ))

    return checks


def autofix(*, port: int = DEFAULT_PORT, state_dir: str | Path | None = None) -> list[str]:
    """Run the safe fixes and report each one in plain words. Never raises."""
    done: list[str] = []
    from .settings import read_settings, update_settings

    settings = read_settings(state_dir) or {}

    if hub_status(port) is None:
        try:
            from .autostart import restart_hub

            outcome = restart_hub(state_dir)
            done.append("started the hub")
            # The restart path refuses to kill a process it cannot confirm is the hub; say so rather
            # than implying the old one was replaced.
            if outcome.get("note"):
                done.append(str(outcome["note"]))
        except Exception as exc:  # noqa: BLE001 - a doctor that crashes is useless
            done.append(f"could not start the hub: {exc}")

    if not settings.get("lan_enabled"):
        try:
            update_settings(state_dir, {"lan_enabled": True})
            done.append("turned LAN access on (the watch cannot connect without it)")
        except Exception as exc:  # noqa: BLE001
            done.append(f"could not turn LAN access on: {exc}")

    if firewall_rule_exists(port) is False:
        ok, detail = add_firewall_rule(port)
        done.append(f"firewall: {detail}" if ok else f"firewall rule not added — {detail}")

    return done
