<p align="center">
  <img src="assets/catalog/banner.png" alt="Hail Hermes — Desktop Voice + Wear OS Companion" width="100%"/>
</p>

<h1 align="center">Hail Hermes</h1>

<p align="center"><em>Talk to your Hermes agent out loud — in the desktop panel, or from a Wear OS / Galaxy Watch paired in four digits.</em></p>

[![checks](https://github.com/KeyArgo/hail-hermes/actions/workflows/checks.yml/badge.svg)](https://github.com/KeyArgo/hail-hermes/actions/workflows/checks.yml)
![tests](https://img.shields.io/badge/tests-403%20passing-brightgreen)
![pane harness](https://img.shields.io/badge/pane%20harness-32%20checks-brightgreen)
![version](https://img.shields.io/badge/version-1.0.0-blue)
![licence](https://img.shields.io/badge/licence-MIT-green)
![python](https://img.shields.io/badge/python-3.10%20%C2%B7%203.13-informational)
![platform](https://img.shields.io/badge/desktop%20%2B%20Wear%20OS-plugin%20%2B%20apk-8a63d2)
![credential reads](https://img.shields.io/badge/credential%20files-read%3A%20none-blueviolet)

![Hail Hermes answering out loud in the desktop panel](assets/screenshots/01-talk.png)

Hail Hermes is a Hermes Agent plugin: a hub, a desktop panel, and an Android watch app, so your
self-hosted agent gets a voice, a face, scheduled nudges, and the wrist's battery as an agent tool.
**The panel is the product and needs no hardware**; the watch is the extension you pair later.

```bash
hermes plugins install KeyArgo/hail-hermes --yes-deps --enable
```

Then restart Hermes Desktop and click **Hail Hermes** in the left rail — the plugin is a page in the
app, not a window behind a chip (the status-bar ⌚ and `Alt+Shift+H` are the quick paths). Press **Run
the 60-second demo**: three real questions, answered aloud through the real hub, with no watch
involved. Pairing a
watch is optional — [docs/INSTALL.md](docs/INSTALL.md) has the steps, and the panel does everything
without one.

Requires Hermes Agent and ffmpeg for speech (`hermes pm install --tools-only` once if the setup check
flags it). Local network only: the watch finds this computer on the same Wi-Fi.

## Why it is not a chat box with extra steps

- **Voice that is honest about itself.** The reply is spoken; the face moves only while audio is
  actually playing. Kill the hub mid-sentence and both stop on the same frame.
- **The agent starts the conversation.** Scheduled nudges reach you: "You said you'd reply to Sam by
  Friday. It's Thursday." Set one in a line — `hermes hail nudge add "Reply to Sam" --at 9am --days
  mon,thu` — and the hub delivers it to a connected watch with no model call, so it cannot be late for
  a reason that needs a network.
- **Sessions on the wrist.** "Continue the project I started on Tuesday" resolves to a real folder,
  not a new chat.
- **Any model, including local.** Hermes subscription, LM Studio, Ollama, vLLM — switch live, and the
  panel's header says which one is answering.
- **A weather fast path** that answers "will it rain?" in about three seconds without a model round
  trip.
- **Built to be checked, not believed.** 403 tests pass (1 skipped) in the plugin suite, 30 more cover
  the mascot frame generator in `tools/facesmith`, a headless harness clicks every control in the pane,
  `tools/audit_watch.py` exercises 18 protocol checks against a live hub as a real device would,
  `tools/audit_voice.py` sends a real WAV and prints the transcript, and a static-analysis gate fails
  the build on new findings. The panel header names the build it is running, read from the hub itself —
  so the number you see is the number that answers.


## In the panel

Four surfaces, not four tabs of the same list. Every image below is rendered from the bundle that
ships, by [tools/pane_shot](tools/pane_shot) — the real plugin code in a real browser, with the host's
window chrome left out because that part is Hermes', not ours.

| **Talk** — the reply is spoken, the face moves only while audio plays | **Character** — eight faces, one voice, saved to your profile |
|---|---|
| ![Talk](assets/screenshots/01-talk.png) | ![Character](assets/screenshots/03-character.png) |

| **Sessions** — a session is a folder on disk, not a new chat | **Settings** — the model list, readable and searchable |
|---|---|
| ![Sessions](assets/screenshots/02-sessions.png) | ![Settings](assets/screenshots/04-settings.png) |

## Why not just a watch app?

A standalone watch client makes the watch the product and your computer a server it talks to. Hail
Hermes is the other way round: the plugin is the product, and the watch is one more surface of it.

| | A standalone watch app | Hail Hermes |
|---|---|---|
| To get started | a tunnel or VPN, ACL edits, a speech engine, a sidecar daemon | install the plugin, start the hub, type four digits |
| Where you work | a 480-pixel circle | a full page in the desktop app, with the watch as the second screen |
| What the watch holds | whatever it needs to reach your machine | a pairing token, and nothing else |
| When it breaks | a chain of services to inspect | one status row that names the piece that is wrong |

The trade cuts both ways, and it is deliberate: a watch-first client can do things this does not —
streaming markdown on the glass, on-device speech, a tailnet-only transport. We chose one thing
installed, one page to work in, and the watch as the part you carry. Markdown rendering, an
on-device wake word and optional tailnet transport are on the roadmap; what you get today is four
digits, a button, and a panel that tells you the truth when something is wrong.

## What's in the panel

- **Talk:** the face of the product and the screen it opens on — the live watch mirror drawn in CSS,
  hold to talk, a text box, and a one-press guided demo. A watch asking to pair raises a banner here.
- **Sessions:** your past conversations, with Open in Hermes.
- **Character:** personality templates, voice with ▶ preview, and a face of your own.
- **Settings:** the setup check, brain and voice, everything else.
- **Watch:** behind **More** — let my watch connect, approve the code, paired devices. The panel is the
  product; the watch is the extension, so it is not a peer tab.
- **Header:** one pill says what the panel is doing and opens Settings — `Ready · Quick ask`, or
  `Hub not running` when it cannot reach the hub.

## Layout

| Path | What | Built by |
|---|---|---|
| `protocol/PROTOCOL.md` | **The contract.** Every component implements this. | human |
| `plugin/` | Hermes hub plugin: WS server, pairing, agent bridge, device tools | Hermes |
| `desktop/plugin.js` | **The desktop pane the app loads.** Byte-identical to the module below — see the note. | Hermes |
| `plugin/hail_hermes/desktop/plugin.js` | The pane's source, beside the Python package (pip layout and tests expect it there) | Hermes |
| `android/` | Phone hub client (Kotlin/Compose): voice, TTS, notifications, share-sheet | Hermes |
| `wear/` | WearOS watch app: push-to-talk, mascot face states | Hermes |
| `simulator/` | Device/hub simulator + pytest suite — test with zero hardware | Hermes/beam |
| `tools/facesmith/` | Mascot frame generator (1-bit idle/blink/talk) + contact sheet | Hermes/ornith |

## The one-line demo

Watch: hold button → speak → Hermes replies aloud. Phone: share any link → Hermes acts.
Hub: Hermes prods the watch — "You said you'd reply to Sam by Friday. It's Thursday."

Hail Hermes uses `<profile>/hail-hermes` for new state. Existing `<profile>/pocket` directories remain in use. Set `HAIL_HERMES_STATE` to override the location; `HERMES_POCKET_STATE` remains supported as a fallback. Use `hermes hail` to manage the hub; `hermes pocket` remains a compatibility alias.

## Rules for all contributors

1. `protocol/PROTOCOL.md` is law. Changes go through a PR against it, never silently.
2. Each component is self-contained; cross-component deps are the protocol only.
3. Every component ships tests and a README section. Python components must pass `pytest` locally.
4. Commit with a descriptive message. One component per branch is fine; `main` is the integration target.
5. Kotlin components must include the Gradle wrapper and a GitHub Actions workflow (`.github/workflows/android.yml`, `wear.yml`) — local Android SDK is not guaranteed.
6. **Never turn `desktop/plugin.js` into a re-export.** Hermes Desktop reads a runtime plugin as source
   and rejects any import other than `@hermes/plugin-sdk` or `react`, so a shim is a hard load failure
   ("unsupported import: ../plugin/hail_hermes/desktop/plugin.js"). Keep it byte-identical to
   `plugin/hail_hermes/desktop/plugin.js`; `plugin/tests/test_desktop_bundle.py` enforces both.

## Known limits

- **Speech rides on Hermes' internals.** The hub imports `tools.tts_*`, `tools.transcription_tools`,
  the CLI audio routes and `agent.auxiliary_client` because Hermes has no public plugin API for
  "speak this" yet. Those imports are lazy and guarded: if a release moves them, the panel keeps
  working as text and says speech is unavailable, rather than failing to load.
- **Model discovery is deliberately shallow.** The hub reads no credential file at all (catalog rule
  11): it offers the configured model, any local endpoint, and the model *names* Hermes has cached.
  A name in that list is visible, not authorised — Hermes decides whether your account may use it,
  and says so if it cannot.
- **The desktop bundle exists twice.** `desktop/plugin.js` and `plugin/hail_hermes/desktop/plugin.js`
  are the same file: the desktop runtime evaluates a plugin as source and allows no imports beyond
  `@hermes/plugin-sdk` and `react`, so there is no module to import from a shared location. A test
  fails if the two copies differ.
- **The seven Nous looks** ship idle/blink/talk frames only; `listening` and `thinking` have no
  artwork yet, and the watch falls back to idle for those two states.

> ⭐ **Enjoying Hail Hermes?** Star this repo on GitHub to help other Hermes Desktop users discover it in the Marketplace.

## More from the InovinLabs Hermes Suite

All six plugins are live in the official Nous Hermes Plugin Catalog — local-first, privacy-first, zero telemetry. Browse the full hub at **[keyargo.github.io/hermes-suite](https://keyargo.github.io/hermes-suite/)**.

| Plugin | What it does | Install |
|---|---|---|
| **[Omniscience](https://keyargo.github.io/hermes-suite/omniscience.html)** | Local LLM tracing, live execution graph & deterministic replay | `hermes plugins install omniscience` |
| **[REVamp](https://keyargo.github.io/hermes-suite/revamp.html)** | Winamp-style music, audiobook & radio player with MilkDrop | `hermes plugins install revamp` |
| **[Aura](https://keyargo.github.io/hermes-suite/aura.html)** | YouTube film pane & 140-preset MilkDrop / Butterchurn visualizer | `hermes plugins install aura` |
| **[Music Studio](https://keyargo.github.io/hermes-suite/music-studio.html)** | AI music generator & songwriting studio (ACE-Step / MiniMax) | `hermes plugins install hermes-music-studio` |
| **[Hail Hermes](https://keyargo.github.io/hermes-suite/hail-hermes.html)** | Push-to-talk voice assistant & Wear OS smartwatch companion | `hermes plugins install hail-hermes` |
| **[Game Center](https://keyargo.github.io/hermes-suite/game-center.html)** | Refereed chess, go, checkers, blackjack & more inside Desktop | `hermes plugins install hermes-gameshelf` |
