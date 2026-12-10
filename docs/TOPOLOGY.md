# How the watch reaches Hermes — the connection map

One hub per computer. The watch and the desktop pane are both *clients* of that hub; the hub is what
talks to Hermes. Nothing on the watch talks to a model directly.

```
  ┌────────────────────────────┐
  │ Wear OS watch              │
  │ app: com.hermes.pocket.wear│  mic → 16 kHz PCM, 20 ms frames (640 bytes)
  │                            │  playback ← 24 kHz reply audio
  └──────────┬─────────────────┘
             │  Wi-Fi, same network as the computer (cleartext, LAN only)
             │  ws://<computer LAN IP>:8767/pocket
             │  first frame: hello {device_id, kind:"wear", caps{push,haptic,battery}}
             │  then: audio_start → binary PCM → audio_end
             │  replies: transcript · state · audio_start/audio_end · notify · haptic
             ▼
  ┌──────────────────────────────────────────────────────────────┐
  │ Hail Hermes hub            (one process, 0.0.0.0:8767)       │
  │   /pocket   clients: watch, phone, desktop pane               │
  │   /control  the computer side: bearer token from              │
  │             <state>/control.token — pairing approval, notify  │
  │   /status   plain HTTP, what the CLI and the pane poll        │
  │                                                              │
  │   speech in   → Hermes tools.transcription_tools              │
  │                  (local faster-whisper, must be installed)    │
  │   the answer  → Hermes agent or the configured quick model    │
  │   speech out  → edge-tts / Kokoro (character's voice)         │
  └───────┬───────────────────────────────┬──────────────────────┘
          │                               │
          │ state on disk                 │ client (websocket device "Hail Hermes Desktop")
          ▼                               ▼
  <hermes>/hail-hermes/            Hermes Desktop app
    settings.json  devices.json      └─ Hail Hermes page (the pane)
    nudges.json    live.json            uses the dashboard plugin API
    control.token  hub.log              http://127.0.0.1:<app port>/api/plugins/hail-hermes/*
    tts-cache/     turns.jsonl

          ▲
          │  `hermes hail …` CLI, and the pane's buttons,
          │  both go through the same /control channel
```

## The three "offline"s, and what each really means

| What you see | What it is | Why it can say offline |
|---|---|---|
| `WearOS Watch` | the watch app's live socket | the app is closed, asleep, or on another network |
| `Hail Hermes Desktop` | the **pane's own socket**, registered like a device so the hub can push to it | the Hail Hermes page is not open — it connects on open and drops when you leave |
| hub `/status` `running:false` | the hub process | it crashed, was stopped, or has not been started |

Devices stay **paired** when they go offline; `last_seen` records when they were last live. Pairing is
not affected by the hub restarting, but every restart drops every open socket.

## Pairing, end to end

1. The watch opens `ws://<computer-lan-ip>:8767/pocket` and sends `hello` with no token.
2. The hub creates a pending request with a match code and sends `pair_pending`.
3. The computer approves — in the pane (Watch tab → Approve) or `hermes hail pair approve <id>`.
4. The hub issues a token; the watch stores it and sends it in future `hello` frames.

`hermes hail pair invite` prints the address to type on the watch and approves the next request. The pane
shows the same address in its **Connect a watch** card.

## Ports and files worth knowing

| Item | Value |
|---|---|
| Hub | `0.0.0.0:8767`, paths `/pocket` `/control` `/status` |
| LAN address to give the watch | `<computer LAN IP>:8767` (shown by `hermes hail doctor`; not a VPN address — the watch cannot reach that) |
| State directory | `%LOCALAPPDATA%\hermes\hail-hermes\` |
| Control token | `<state>/control.token` (bearer, local only) |
| Hub log | `<state>/hub.log` — every connect, STT result and turn timing |
| Watch APK | `hail-wear-debug.apk` on the [v1.0.1 release](https://github.com/KeyArgo/hail-hermes/releases/tag/v1.0.1); not shipped in the plugin |

## What can break, and the tell

| Symptom | Look at | Usual cause |
|---|---|---|
| Watch connects, then no answer | `hub.log`: `turn failed: … transcription failed` | `faster-whisper` not installed (declared in `plugin.yaml` `python_dependencies`) |
| Watch never appears | pane card / `hermes hail doctor` | app closed, wrong Wi-Fi, or a stale IP after DHCP moved the computer |
| Pane says connecting forever | `hermes hail doctor` | hub down, or LAN access off |
| Everything offline after a restart | expected | hub restarts drop all sockets by design |
