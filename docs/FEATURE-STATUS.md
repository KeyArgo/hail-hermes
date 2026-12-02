# Feature status — what works, what was broken, what is not really there

Audited against the live hub on this machine, not against the docs. Every "works" below has a command
or a wire result behind it; every "not there" was checked in the source.

Run the audits yourself:

```bash
python tools/audit_watch.py     # 18 protocol checks over the wire, as a real device
python tools/audit_voice.py     # a real WAV in, the transcript out
python -m pytest plugin/tests   # 377 unit tests
node tools/pane_jsdom/run.mjs   # the pane in jsdom, 0 failed
```

## Works, verified live

| Feature | Evidence |
|---|---|
| Pairing (code, approve, token) | `audit_watch`: challenge issued, approval issues a token, `welcome` received |
| Voice in (speech to text) | `audit_voice`: 1.6 s WAV → *"What can you do for my wrist?"* in 1.0 s, local whisper |
| Voice out (speech) | `audio_start` / `audio_end` frames with real PCM for every answer |
| Text answers | first words at 3.1 s, first audio 5.5 s on a cold turn |
| Weather fast path | first text **0.2 s**, first audio 1.3 s — the fast path is real, not a doc claim |
| Long answers + interrupt | 22.7 s turn, `interrupt` cancels cleanly |
| Sessions on the wrist | `list_sessions` returns 8 real sessions |
| Recap | returns a spoken line from the session store, no model call |
| Settings from the watch | get/set accepted; an unknown key refused with `bad_setting` |
| Model list | five presets, configured default first (fixed today — see below) |
| Model switch | `set_setting` applies live; invalid values refused |
| Agent tools | `notify`, `haptic` and `battery` all answered over the wire |
| Oversize guard | a 4,000+ character utterance refused with `too_long` |
| Desktop pane | pane harness renders every tab with 0 failures; sessions/character/settings exercised |

## Broken, found during this audit, fixed

| What | How it looked | Fix |
|---|---|---|
| **Speech-to-text was dead** | Watch connected, sent audio, hub logged `turn failed: transcription failed` — from the wrist, an app that never answers | `python_dependencies: faster-whisper` in the manifest. It was never installed in this Hermes build. Verified end-to-end after the fix |
| **Model list was empty** | `list_models` returned 0 items unless the owner hand-curated `watch_model_presets` — which is empty by default, so "pick any model" offered nothing | `preset_options` now falls back to what the machine can see (five, default first) |
| **Recap audit was lying** | The check passed on an empty string because it read `text` while the hub sends `line` | Audit reads either and requires words |

## Claimed in the README but not in the code

| Claim | Reality |
|---|---|
| *"Scheduled nudges reach you"* / "the agent starts the conversation" | **Was vapour; now built.** `plugin/hail_hermes/nudges.py` + a hub tick every 30 s + `hermes hail nudge add … --at 9am --days mon,thu`. Verified on a real socket: the notify arrived. Missed nudges expire after a 10-minute grace window rather than arriving late |
| *"phone/watch clients"* | One Android app (`android/`), installed on a watch. Its manifest declares no watch feature and phone use was never tested |
| *"device sensors as agent tools"* | One sensor: battery, and a device that has not reported returns `mv: null` |
| *"30 more [tests] for the face generator"* | **True** — `tools/facesmith` is a real generator with 30 passing tests. An earlier version of this audit wrongly called it vapour because it searched `plugin/tests` only. `/face` (image upload) is a separate feature |
| *"380 tests passed"* | 403 in the plugin suite today (1 skipped) plus 30 for `tools/facesmith`; the README now says so |

## Cannot be checked from here

- Whether haptics feel right and push notifications actually arrive on a physical watch — the wire
  accepts them, the device is the missing half.
- The Wear OS app's own screens: installing needs wireless adb and the watch on this network.
