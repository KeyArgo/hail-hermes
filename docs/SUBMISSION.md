# Hackathon submission — copy to paste

Everything the form, the X post and the catalog PR ask for, in words ready to paste. Keep the same
sentence in all three so a judge who reads one and then the other is not meeting two products.

## Positioning: the watch is the product, the plugin is why it exists

Judges should leave thinking *"I want that watch"* — and understanding that the plugin is what makes
the watch worth wearing. The watch is the body and the moment; the plugin is the brains, the voice,
the hub, and the thing the hackathon actually installs. Lead every surface with the wrist, then show
that a plugin is doing the work.

## Typeform — short description (≈65 words, use this one)

> Your Hermes agent, on your wrist. A Samsung Galaxy Watch pairs to your own machine in four digits:
> hold it, talk, and the agent answers out loud through a face that moves only while audio is really
> playing. The Hail Hermes plugin is what makes the watch worth wearing — it runs the hub on your
> machine, carries the voice and the session, and appears in the desktop panel so you can meet it
> before you ever buy the watch.

## Typeform — if the field is a single line

> Your Hermes agent on your wrist: a Samsung Galaxy Watch that talks back, powered end to end by the
> Hail Hermes plugin.

## Is the plugin needed? Yes — it is the entry

The hackathon is judged on a **plugin**: the submission is a PR that adds the plugin to the Hermes
catalog, and a judge installs it with `hermes plugins install hail-hermes`. A watch APK cannot be
entered on its own, cannot be installed by a Hermes user, and scores as an app rather than a plugin.
The plugin is also what makes the watch worth wearing: it is the hub, the agent bridge and the voice.
**One product, two bodies — the plugin is the brains, the watch is the body**, and the desktop panel is
how a judge without hardware meets it.

## X post (≤280, tag @NousResearch)

> My Samsung Galaxy Watch is now my Hermes agent. Hold it, talk, it answers out loud — mouth moving
> only while audio really plays. Built the Hail Hermes plugin for the @NousResearch hackathon to make
> the watch worth wearing: hub on my machine, four-digit pairing, desktop panel included for when
> you're not wearing it.

## Links the form wants

| Field | Value |
|---|---|
| Plugin | Hail Hermes (`hail-hermes`) |
| Repo | https://github.com/inovinlabs/hail-hermes |
| Demo (X) | _(paste the post URL once the video is up)_ |
| Catalog PR | _(paste the PR URL once opened)_ |

## Catalog PR description (NousResearch/hermes-agent)

> **hail-hermes — voice-first companion for Hermes Agent**
>
> Turns a self-hosted Hermes agent into something you can talk to: a desktop panel with push-to-talk
> and spoken replies, a drawn watch mirroring the same session, and one-time four-digit pairing with a
> Wear OS watch that then answers from the wrist.
>
> **Hermes surfaces used:** `ctx.register` status-bar items and workspace pane, `ctx.rest` against the
> plugin's own dashboard routes, `ctx.register_cli_command`, `ctx.i18n`, and the dashboard backend API.
> No core overrides; one desktop bundle that imports only `@hermes/plugin-sdk` and `react`.
>
> **Behaviour a user should know before installing (rule 13):**
> - Runs a **local WebSocket hub** (default port 8767, discovery on UDP 8768) bound to the LAN, because
>   the watch connects over the local network. Nothing is exposed to the internet.
> - Calls **public weather and geolocation APIs** (`api.open-meteo.com`, `ipwho.is`,
>   `geocoding-api.open-meteo.com`) for the "will it rain?" fast path, with no key and no account.
> - **Speaks audio** through ffmpeg / the host's TTS, and captures microphone audio only while
>   hold-to-talk is pressed.
> - Stores state under `<profile>/hail-hermes/` (override with `HAIL_HERMES_STATE`).
> - Ships two **Gradle wrapper jars** (`android/`, `wear/`) — the official Gradle wrappers needed to
>   build the phone and watch clients with the committed wrappers. No other binaries; no self-updater.
>
> **Testing at the pinned commit:** `hermes plugins validate` passes (manifest, loadable, capability
> probe, security scan, no core override, desktop surface). 380 pytest tests pass (410 across the three suites), plus a 32-check jsdom harness
> that clicks every control in the panel.

## Readiness — what is still open (2026-11-10)

| Item | State |
|---|---|
| `hermes plugins validate` | **passes** |
| Tests / harness / static gate | 380 passed 1 skipped · 32 harness checks · `aislop ci` exit 0 |
| Public repository | **blocked** — `inovinlabs/hail-hermes` is currently **private**; the catalog needs a public cloneable repo |
| Screenshots | **stale** — `assets/screenshots/` still shows the five-tab panel with Watch as a peer tab and a `vunknown` chip; must be re-shot on build 303+ |
| Demo video | **not recorded** (script ready: `docs/DEMO-SCRIPT-PANEL.md`) |
| X post | **not published** |
| Catalog PR | **not opened** — entry draft in `docs/plugin-catalog-entry.yaml` |
