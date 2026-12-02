# Watch pairing runbook — what actually has to be true

Verified on levy9-w (Windows, 2026-11-07) against `lane/test-watch`, watch SM-R925U (`RFATA0GMX4X`).
Every step below was run, not assumed.

## The five things that must all be true

1. **A hub is running.** Nothing on this laptop runs the hub by default. Without it the watch sits on
   "Looking for your computer…" forever and every check below fails.
   ```
   C:\Users\Argo\work\start-hub.bat          # detached; log at C:\Users\Argo\work\hub.log
   netstat -ano | findstr 0.0.0.0:8767       # must show LISTENING
   ```
   The desktop Hail pane also starts a hub on demand (`autostart.ensure_hub`), but it binds 127.0.0.1
   and only adds LAN listeners when the toggle below is on.

2. **LAN mode is on.** Stored in `%LOCALAPPDATA%\hermes\hail-hermes\settings.json` as
   `{"lan_enabled": true}`. This is the "Let my watch connect" switch. When it is false the hub sends
   no discovery beacon, so the watch never finds the laptop.
   `hermes hail settings lan_enabled` must print `True`.
   (`hermes hail settings lan_enabled true` fails with "must be a boolean" — write the JSON file instead,
   or use the pane toggle.)

3. **Laptop and watch are on the same subnet.** 192.168.4.38 (laptop) / 192.168.4.28 (watch). The hub
   must be reachable on 8767/UDP 8768. Windows firewall already allows python.exe inbound on
   Private+Public, so no rule was needed.

4. **The watch app is installed and allowed to run.** Package `com.hermes.pocket.wear`.
   ```
   C:\Users\Argo\work\platform-tools\adb.exe connect 192.168.4.28:39481
   ```
   Launch: `adb -s 192.168.4.28:39481 shell am start -n com.hermes.pocket.wear/.MainActivity`

5. **The screen must be on when you approve.** See the trap below.

## Pairing, start to finish

```
hermes hail pair list                 # shows the 4-digit code the watch is displaying
hermes hail pair approve <code>       # <code> as printed, e.g. 8893
hermes hail devices                   # must say: ... wear connected caps=push,haptic,battery
```

The app keeps its token in `devices.json`, so a code is only needed once. After that it reconnects on
its own — but only while it is in the foreground and the screen is on.

## Traps found today

- **Approving while the watch sleeps silently wastes the code.** Samsung froze the app
  (`freezePackage com.hermes.pocket.wear … reason: LEV`) the moment the display slept. The CLI said
  "approved", the hub then found the socket closed, and the app came back showing a *new* code.
  Wake the watch, confirm the code is on screen, then approve within a few seconds.
- **The app deliberately disconnects ~30 s after it goes idle** (`IDLE_DISCONNECT_DELAY_MS = 30_000`).
  `hermes hail devices` showing `offline` is normal when the watch face is showing. Bring the app to the
  front and it comes back without re-pairing.
- **Screenshots of a sleeping watch are solid black (~1.8 KB).** `adb shell input keyevent KEYCODE_WAKEUP`
  then capture immediately; a real frame is 18–50 KB.
- **If a turn is cut off, the app can hang on "Speaking…" and stop reconnecting.** Seen after the socket
  dropped while a `say` was playing: the screen stayed on "Speaking…", `hermes hail devices` said
  `offline`, and bringing the activity forward changed nothing. Recover with a real restart:
  ```
  adb -s 192.168.4.28:39481 shell am force-stop com.hermes.pocket.wear
  adb -s 192.168.4.28:39481 shell am start -n com.hermes.pocket.wear/.MainActivity
  ```
  It reconnects with the saved token in ~8 s. `am start` alone is a no-op when the app is already running.
- **`svc power stayon true` is ignored** on this watch (`mStayOn=false`), and
  `settings put system screen_off_timeout 600000` does not survive long either. Do not rely on them.
- **ffmpeg was missing, which broke every voice reply.** `hermes hail say` still returned
  `{"audio": true}` — that flag only means a TTS engine object exists, not that audio was produced.
  Fixed with `hermes pm install --tools-only` (installs ffmpeg 9.0.1 into
  `%LOCALAPPDATA%\hermes\tools\ffmpeg-9.0.1-win32-x64\bin`). Before: `adb shell dumpsys audio` showed no
  player for uid 10163. After: `AudioPlaybackConfiguration … type:android.media.AudioTrack
  u/pid:10163 state:started usage=USAGE_MEDIA content=CONTENT_TYPE_SPEECH`.
- **Cosmetic:** while speaking, the watch shows "Speaking…" and an Interrupt button, but the mascot's
  mouth stays closed — the face does not animate during playback.

## How to prove the link end to end (no talking needed)

```
hermes hail notify "Hail Hermes" "link check"      # {"delivered": true}
adb -s 192.168.4.28:39481 shell dumpsys notification --noredact | findstr com.hermes.pocket.wear
hermes hail say "one two three"                    # watch shows Speaking…, audio out
adb -s 192.168.4.28:39481 shell dumpsys audio | findstr 10163
```
`%LOCALAPPDATA%\hermes\hail-hermes\live.json` mirrors the state the desktop pane reads: `devices[]`,
`mirror.screen`, `mirror.reply`.
