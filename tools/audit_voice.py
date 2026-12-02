"""Audit the VOICE IN path against the live hub: send a real WAV and see what the hub heard.

The text audit proves the turn pipeline; it says nothing about speech-to-text, which is the half that
was silently dead (faster-whisper was never installed, so the hub logged "transcription failed" and the
watch looked broken). This pairs a throwaway device the way audit_watch.py does, streams a real 16 kHz
WAV in the watch's own frame size, and prints the transcript.

Run with the hub up:  python tools/audit_voice.py [--wav path]
"""

from __future__ import annotations

import argparse
import asyncio
import json
import secrets
import sys
import time
import wave
from pathlib import Path

import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_watch import Device  # noqa: E402  (same protocol client the wire audit uses)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WAV = ROOT / "plugin" / "hail_hermes" / "assets" / "sample-question.wav"
FRAME_BYTES = 640  # 20 ms of 16 kHz mono 16-bit — the watch's own frame size


def read_pcm(path: Path) -> bytes:
    with wave.open(str(path), "rb") as wav:
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2:
            raise SystemExit(f"{path}: need mono 16-bit PCM, got {wav.getnchannels()}ch/{wav.getsampwidth() * 8}bit")
        if wav.getframerate() != 16000:
            raise SystemExit(f"{path}: need 16 kHz, got {wav.getframerate()} Hz")
        return wav.readframes(wav.getnframes())


def drain(dev: Device, state: dict) -> bool:
    """Consume whatever the hub has said. Returns True once a final transcript is in hand."""
    while dev.inbox:
        msg = dev.inbox.pop(0)
        kind = msg.get("type")
        if kind == "error":
            state["error"] = f"{msg.get('code')}: {msg.get('message')}"
            return True
        if kind == "transcript":
            text = str(msg.get("text") or "")
            if msg.get("final"):
                state["final"] = text
                return True
            if text and not state["partial"]:
                state["partial"] = text
    return False


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="ws://127.0.0.1:8767/pocket")
    ap.add_argument("--control", default="ws://127.0.0.1:8767/control")
    ap.add_argument("--wav", default=str(DEFAULT_WAV))
    args = ap.parse_args()

    pcm = read_pcm(Path(args.wav))
    token_file = Path.home() / "AppData" / "Local" / "hermes" / "hail-hermes" / "control.token"
    if not token_file.is_file():
        raise SystemExit(f"no control token at {token_file} — is the hub running?")
    headers = {"Authorization": f"Bearer {token_file.read_text(encoding='utf-8').strip()}"}

    control = await websockets.connect(args.control, open_timeout=10, additional_headers=headers)
    ws = await websockets.connect(args.url, open_timeout=10, max_size=2**22)
    dev = Device(ws)
    await dev.start()

    await dev.send(type="hello", v=2, device_id="voice-" + secrets.token_hex(4), kind="sim",
                   name="voice-audit", caps={"push": True, "haptic": True, "battery": True}, modes=False)
    pending = await dev.wait_for("pair_pending", 15)
    if not pending:
        print(f"FAIL  pairing: got {[m.get('type') for m in dev.inbox]}")
        return 1
    await control.send(json.dumps({"id": "1", "op": "pair_approve", "args": {"request_id": pending["request_id"]}}))
    await dev.wait_for("paired", 15)
    await dev.wait_for("welcome", 10)
    dev.clear()

    print(f"sending {len(pcm) / (16000 * 2):.1f}s of speech ({len(pcm)} bytes) from {Path(args.wav).name}")
    # The bracket is JSON, the audio between it is BINARY pcm16le — protocol/PROTOCOL.md, and the
    # reason a JSON-hex attempt produced silence: the hub ignores frames it cannot read as PCM.
    await dev.send(type="audio_start", v=2, codec="pcm16le", rate=16000)
    for offset in range(0, len(pcm), FRAME_BYTES):
        await dev.ws.send(pcm[offset:offset + FRAME_BYTES])
    await dev.send(type="audio_end", v=2)

    state = {"partial": "", "final": "", "error": ""}
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if drain(dev, state):
            break
        await asyncio.sleep(0.25)

    if state["error"]:
        print(f"FAIL  hub error: {state['error']}")
        return 1
    heard = (state["final"] or state["partial"]).strip()
    if heard:
        print(f'PASS  speech-to-text: "{heard[:140]}"')
        return 0
    print("FAIL  speech-to-text returned nothing")
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
