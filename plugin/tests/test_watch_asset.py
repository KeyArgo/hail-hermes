"""The watch APK is a release download, never a tracked file.

The Hermes plugin catalog refuses any tracked compiled binary (rule 17): the install subdir is the repo
root, so a tracked APK would ship inside every plugin install where nobody can review it. The app is
built from ``wear/`` and attached to the GitHub release instead, and the guides link there.
"""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
RELEASE_APK = "https://github.com/KeyArgo/hail-hermes/releases/download/v1.0.1/hail-wear-debug.apk"


def _tracked() -> list[str]:
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files"], capture_output=True, text=True, check=False)
    return out.stdout.splitlines() if out.returncode == 0 else []


def test_no_compiled_binary_is_tracked():
    tracked = _tracked()
    if not tracked:  # not a git checkout (an installed copy): the install itself is the proof
        assert not list(ROOT.glob("assets/*.apk")), "an APK ships inside the plugin"
        return
    binaries = [p for p in tracked if p.lower().endswith((".apk", ".aab", ".jar", ".dex", ".so", ".exe", ".dll"))]
    assert not binaries, f"tracked compiled files: {binaries}"


def test_guides_point_at_the_release_download():
    for doc in (ROOT / "docs" / "INSTALL.md", ROOT / "docs" / "TEST-ON-WATCH.md"):
        text = doc.read_text(encoding="utf-8")
        assert RELEASE_APK in text, f"{doc.name} does not link the release APK"
        assert "assets/hail-wear" not in text, f"{doc.name} still points at a tracked APK"
