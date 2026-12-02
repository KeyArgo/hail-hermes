# Getting it onto the watch

Everything here is for the watch half. The panel needs none of it.

## 1. Install the APK

The APK ships in this repo at `assets/hail-wear-1.0.0-debug.apk`, and installing the plugin put a copy
in your Hermes data dir:

```bash
# Windows
%USERPROFILE%\AppData\Local\hermes\plugins\hail-hermes\assets\hail-wear-1.0.0-debug.apk
# macOS / Linux
~/.hermes/plugins/hail-hermes/assets/hail-wear-1.0.0-debug.apk
```

There is no Play Store listing and no GitHub release, so that file is the only distribution. It is
debug-signed — Android will show it as an unknown developer and Play Protect may ask you to confirm.
That is normal for a sideloaded build.

Requirements: **Wear OS 3 or newer** (`minSdk` 30 — Galaxy Watch 4 and later), and the watch on the
**same Wi-Fi** as the computer running Hermes.

On the watch: **Settings → System → About → Developer options → Wireless debugging**, and note the IP
and port it shows. Then, on the computer:

```bash
adb pair <watch-ip>:<pair-port>     # the six-digit code the watch shows
adb connect <watch-ip>:<port>
adb install -r hail-wear-1.0.0-debug.apk
```

`adb pair` is a one-time step per watch; `adb connect` is what you re-run after the watch reboots.

## 2. Build it yourself, if you would rather

You need a **JDK** (not a JRE), the Android SDK with platform 35, and Gradle. The wrapper jar is not committed
(it is a binary nobody can review), so generate it once:

```bash
cd wear
gradle wrapper   # once; writes gradle/wrapper/gradle-wrapper.jar
./gradlew :app:assembleDebug
# → app/build/outputs/apk/debug/app-debug.apk
```

A machine with only a Java runtime fails with
`Toolchain installation … does not provide the required capabilities: [JAVA_COMPILER]`; that is the
JDK missing, not the project. `JAVA_HOME` must point at a kit whose `bin/javac` exists.

## 3. Pair

1. In the panel, open **Watch** (the ⌚ tab under **More**) and press **Let my watch connect**.
   The hub only accepts pairings while this is on, and it is **off by default** — a watch that finds
   nothing is usually this switch.
2. Open **Hail Hermes** on the watch. It finds the computer on the same Wi-Fi and shows a four-digit
   code.
3. Match that code in the panel and press **Approve**. Keep the watch awake; codes expire after five
   minutes.
4. Pairing is permanent for that watch. To move it to another computer, open ⚙ on the watch and choose
   **Pair a new computer**.

If the code never appears, the watch cannot reach the hub: check that port 8767 is not blocked by a
firewall, that both devices are on the same network, and that the panel's status row says **Ready**
rather than **Connecting**.

## 4. What to check once it is connected

1. The status bar ⌚ chip, then **Open big** — all four tabs present?
2. **Talk** from the watch: does the panel show the same exchange live?
3. Ask a long question and let the screen turn off: does the answer play to the end?
4. Ask something slow: does the watch stay on a thinking state and then give a plain error instead of
   hanging?
5. **Character**: pick a personality, a voice and a face — does the watch change with it?
6. **Sessions**: **Open in Hermes** — does the right conversation open?

For anything that misbehaves, the pane's status row names which piece is wrong; a note of what it said
is more useful than a description of the symptom.
