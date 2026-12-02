"""The watch APK ships inside the repo.

There are no GitHub Releases here on purpose (an early project decision: the first public KeyArgo release is the
first non-dev version), which makes a plugin install the only way a wear user gets the app without an
Android SDK. If assets/ disappears or the guides go back to pointing at a release page, every
instruction we give a judge leads to a 404 — so the tests hold both ends down.
"""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[2]
APK = ROOT / "assets" / "hail-wear-1.0.0-debug.apk"


def test_apk_ships_with_the_repo():
    assert APK.is_file(), f"watch APK is missing: {APK}"
    # A truncated or placeholder file would pass is_file() and still be useless on a watch.
    assert APK.stat().st_size > 5_000_000, f"APK looks truncated: {APK.stat().st_size} bytes"


def test_apk_is_an_installable_archive():
    with zipfile.ZipFile(APK) as apk:
        names = apk.namelist()
    assert "AndroidManifest.xml" in names
    assert any(name.endswith(".dex") for name in names), "no classes.dex — not an APK"


def test_guides_point_at_the_file_not_a_release():
    for doc in (ROOT / "docs" / "INSTALL.md", ROOT / "docs" / "TEST-ON-WATCH.md"):
        text = doc.read_text(encoding="utf-8")
        assert "releases/latest" not in text, f"{doc.name} still points at a release page"
        assert "assets/hail-wear-1.0.0-debug.apk" in text, f"{doc.name} does not name the shipped APK"
