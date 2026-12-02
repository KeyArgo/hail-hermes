# Catalog submission — Hail Hermes

Everything the catalog PR and the submission form need, in the words they should be pasted as. One
sentence is reused across the catalog card, the README's first line and the video thumbnail, so a
skimming judge meets the same claim three times.

## One line (catalog card, ~140 chars)

> Talk to your Hermes agent out loud in the desktop panel — voice replies, proactive nudges, sessions on disk. Pair a watch later.

## Short description (listing body, ~60 words)

> Hail Hermes gives Hermes a voice, a face and a wrist. The desktop panel holds a push-to-talk
> conversation that answers aloud, with a drawn watch mirroring the same session; a weather fast path
> answers in about three seconds. Pair a Wear OS watch in four digits and the same agent answers from
> your arm. Works with a Hermes subscription or a local model, and needs no hardware to try.

## What it does that a prompt or a skill cannot

- Runs a **long-lived hub** (WebSocket + agent bridge) that a wrist device talks to, with one-time
  four-digit pairing and a permissioned settings surface the watch may change.
- **Speaks** replies and animates a face from real audio playback, so the mouth cannot move without
  sound.
- Exposes **device tools** to the agent — notify, say, haptic, battery — on connected phones and watches.
- Keeps **sessions on disk** so "continue Tuesday's project" resolves to the real folder.
- Puts a **destination in the app**: a Hail Hermes entry in the desktop's own left rail, opening a full
  page (plus a status-bar chip and a shortcut for the quick path) — not a hidden panel behind a menu.

## Install

```bash
hermes plugins install inovinlabs/hail-hermes --yes-deps --enable
```

Optional watch app: see `docs/INSTALL.md`. The panel is fully usable without it.

## Facts a reviewer will check

| | |
|---|---|
| Repo | https://github.com/inovinlabs/hail-hermes (branch `main` is the release line) |
| Licence | MIT |
| Tests | 410 across three suites: plugin + simulator 380 (+1 skipped), facesmith 30; the pane harness adds 32 checks |
| Harness | `tools/pane_jsdom` clicks every control in the panel headlessly; 23 checks |
| Gate | `aislop ci` — fails the build on new findings only |
| Dependencies | none in the panel; no npm, no build step |
| Version | panel header carries `v<version> · <date> · <commit>`, filled from `/v1/version` |

## Assets to attach

1. **Catalog card / thumbnail**: the panel with the drawn watch large, mid-answer, captioned
   "It talks back." No watch hardware in the thumbnail.
2. **Screenshot 2**: beat 4 — the moment the hub is killed mid-sentence (shows honesty, not polish).
3. **Screenshot 3**: Sessions with a real project open in Hermes.
4. **Video**: `docs/DEMO-SCRIPT-PANEL.md`, ≤90 s, posted on X tagging `@NousResearch`.

## Submission checklist

- [ ] PR adding the entry to the Hermes plugin catalog
- [ ] Demo on X, tagging `@NousResearch`
- [ ] Both links through `form.typeform.com/to/FwJLvOln`
- [ ] `plugin.yaml` description, README first line and catalog card agree
- [ ] Fresh machine: install → open panel → **Run the 60-second demo** → answers with no watch
