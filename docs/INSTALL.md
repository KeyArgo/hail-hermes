# Install Hail Hermes

Two commands and one switch. You do not copy files anywhere.

## 1. Install the plugin

```bash
hermes plugins install KeyArgo/hail-hermes --yes-deps --enable
```

That is the real repo — source, tests, watch app and all. One command, dependencies included, plugin
turned on. If Hermes shows a security scan, read it: this build reports no findings.

Or do the whole computer side at once — install, start the hub, check it answers:

```bash
bash tools/quickstart.sh
```

## 2. Turn on the desktop part

Hermes Desktop → **Settings → Capabilities → Plugins** → **Hail Hermes** → on, including its
**Desktop part**. Restart Hermes Desktop once if the ⌚ mark does not appear.

## 3. Open it

Click the **⌚ Hail Hermes** mark in the status bar at the bottom of the Hermes window. That panel is
the product: talk, character, sessions, watch pairing, settings.

Press **Check my setup** first. It says, in plain words, anything still missing — usually just ffmpeg
for speech (`hermes pm install --tools-only` once, then `hermes hail restart`).

## 4. Talk

Hold the button in the pane and speak, or type. The answer is spoken aloud. **No watch is required** —
the pane is the same agent and the same voice.

## 5. A watch, if you have one

The watch app is a separate Android app; the plugin only contains the computer half, and no plugin can
install a second Android app on your behalf.

Download it from the [v1.0.1 release](https://github.com/KeyArgo/hail-hermes/releases/tag/v1.0.1): **[`hail-wear-debug.apk`](https://github.com/KeyArgo/hail-hermes/releases/download/v1.0.1/hail-wear-debug.apk)**. The plugin
itself carries no compiled files; the APK is built from `wear/` by the `apk` workflow and attached to
the release.

There is no Play Store listing, so the release is the only distribution. It is
**debug-signed**: Android will call it an unknown developer, and Play Protect may ask you to confirm.
That is expected for a sideloaded build.

Installing it needs adb with wireless debugging on the watch:

```bash
adb connect <watch-ip>:<port>        # the port is shown in the watch's developer options
adb install -r hail-wear-debug.apk
```

Requires **Wear OS 3 or newer** (the APK's `minSdk` is 30 — Galaxy Watch 4 and later). To build it
yourself instead, you need a JDK, the Android SDK (platform 35) and Gradle, then `cd wear && gradle wrapper && ./gradlew
:app:assembleDebug` (the wrapper jar is generated, not committed); a machine with only a Java *runtime* will fail with
`Toolchain installation … does not provide the required capabilities: [JAVA_COMPILER]`.

Then, with the app on the watch:

1. In the pane, press **Let my watch connect**.
2. Open **Hermes Wear** on the watch; it finds this computer on the same Wi-Fi.
3. It shows a 4-digit code — match it in the pane, then **Approve**.
4. Keep the watch screen awake while you approve. Codes expire after 5 minutes.

Pairing once is permanent for that watch. To move to another computer, open the ⚙ on the watch and
choose **Pair a new computer**.

**No watch?** Everything works in the pane: same agent, same voice, same sessions. That is the
intended way to try it before pairing hardware.

## If something looks wrong

| Symptom | What to do |
|---|---|
| No ⌚ mark in the status bar | Plugins → Hail Hermes → turn on the Desktop part, restart Hermes Desktop |
| "hub is not running" | `hermes hail restart` |
| No sound | `hermes pm install --tools-only`, then `hermes hail restart` |
| Model list looks empty | that list is *optional* Quick Ask endpoints; the picker above it is what replies |
| Watch will not pair | codes expire — press **Let my watch connect** again for a fresh one |
