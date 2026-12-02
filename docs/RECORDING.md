# Recording and screenshots — exact shots

Everything needed to produce the submission media without improvising. Written against the build in
this repo (the panel reads its own version from the hub, so the pill in the top-right of the page is
the build you are shipping).

Two products of this document:

- **five screenshots** — the catalog card, the README, and the video thumbnail source;
- **one 90-second video** — the thing judges actually score.

Shoot both on the same machine, in the same session, with the same theme, so the repo and the video
look like one product.

---

## 0. Set the stage once (10 minutes, before anything is captured)

| | |
|---|---|
| Window | Hermes Desktop maximised on a **1600×1000** display area (macOS/Windows: 1600×1000 window; Linux: that geometry). Screenshots are taken at this size; the video crops from it. |
| Theme | The app's **dark** theme. Both the panel and the rail must be dark; a light pane inside a dark app reads as a different product. |
| Zoom | 100 %. A judge comparing two screenshots can see a 110 % zoom, and text clips. |
| Notifications | Off (OS do-not-disturb **and** close the app's own toasts). One stray toast ruins a take. |
| Hub | Running before the first shot: `hermes hail serve` in a terminal you keep off-camera. |
| Model | A model chosen in **Settings → Brain**, so the pane does not say "No model yet". With 300+ models authorised, the search box does the work: type `ernie` or `gemini` and click the row. |
| Microphone | A real mic that the app can see. If the pane says "No microphone found", the talk beat cannot be recorded — fix that first, it is the one thing that cannot be faked. |
| Clean transcript | Start with an empty conversation. A transcript full of earlier test lines is the first thing a reviewer notices. |

Verify the hub is up before shooting: the status row reads **Ready** and the pill in the header says
`Ready · <mode>`.

---

## 1. The five screenshots

Save into `assets/screenshots/` with these names — the catalog and the README reference them.

### `01-talk.png` — the hero

The page at `/hail` on the **Talk** tab, after one real question has been answered.

Must be visible:
- the **left rail** with the **Hail Hermes** entry (proves it is a place in the app, not a floating box);
- the tab strip — **Talk · Sessions · Character · Settings**, then **⋯ More** outside it;
- the drawn watch, **READY**, and the line "No watch paired — this preview runs the real hub…";
- **one answer in the transcript**, spoken (the face mid-word is ideal);
- the **version pill** top-right, e.g. `v1.1.0-dev.319`.

Must **not** be visible: "No model yet", "No microphone found", "Connecting…", any toast, any
monospace `v… · date · sha` string (that shape is gone — if you see it, the old build is loaded).

### `02-pairing.png` — the watch asks to join

With the simulator acting as a real device:

```bash
cd simulator && python -m pocket_sim device --url ws://localhost:8767/pocket --kind wear --name sim-device
```

Must be visible: the pairing banner on **Talk** with a **four-digit code**, the watch name, and
**Approve / Deny**. This is the one shot that explains pairing without hardware.

### `03-character.png` — voice and skins

**Character** tab. Must show two or three skins and a voice preview control. The point of the shot is
"it has a personality you can change", not a settings table.

### `04-sessions.png` — a real folder

**Sessions** tab after a spoken "continue the project I started on Tuesday". Must show a **real path
on disk** and a real session title. Nothing demonstrates the agent bridge faster.

### `05-settings.png` — the Brain

**Settings** tab, scrolled to the model search with a filter typed (e.g. `gem`), showing
`n of 5 chosen · m of k shown`. Must show the same **version pill** as shot 01 — one chip, one
product — and the numbered 1–5 chosen list if any models are pinned.

Optional sixth, only if it is clean: **More → Watch** with nothing paired, to show the surface exists.

---

## 2. The 90-second video

Square **1080×1080**, one take, captions burned in (judges scroll on phones, muted). The watch appears
at 1:10 and not before — the panel is what every judge has.

| Time | Do this | On screen | Caption (burn in) |
|---|---|---|---|
| 0:00–0:06 | Click **Hail Hermes** in the left rail | the page opening on Talk, version pill visible | "A Hermes plugin with a voice, a face, and a wrist." |
| 0:06–0:16 | Type "will it rain today?" and press **Send** | answer spoken; the face moves **only** while audio plays | "Answers out loud in about three seconds." |
| 0:16–0:28 | Ask something long, and mid-answer kill the hub in a visible terminal (`Ctrl-C` on `hermes hail serve`) | sound and face stop on the same frame | "Her mouth is driven by real audio. Kill the audio and it stops dead." |
| 0:28–0:32 | Restart the hub, watch the status row go **Ready** | the pane reconnects by itself, no clicks | "It reconnects on its own." |
| 0:32–0:46 | **Sessions** → "continue the project I started on Tuesday" | a real folder path, the session opens in Hermes | "Spoken requests land on real project folders." |
| 0:46–0:58 | **Character**: switch skin, preview a voice | face and voice change live | "Two voices, several faces, switchable live." |
| 0:58–1:10 | **Settings → Brain**: type `gem` in the search, pick a model, show `1 of 5 chosen`, reorder with the arrows | the pill in the header changes source | "Any model — local or hosted. Search it, pin your five, order them." |
| 1:10–1:26 | Start the simulator, approve the four-digit code on **Talk**, then ask the same question and let the wrist answer | the pairing banner, then the watch speaking | "Pair a watch in four digits. Same agent, same session, from your wrist." |
| 1:26–1:33 | Scroll the rail once, end on the version pill | the app with Hail Hermes as a destination | `hermes plugins install inovinlabs/hail-hermes` |

**The claim the 90 seconds must land:** this is not a watch accessory and not a settings page — the
desktop panel is a working conversation with a voice and a face, and the wrist is the same agent
reaching you later. Say that in the first six seconds and again at the end.

### Lines to say (read them, do not improvise)

1. "This is Hail Hermes — a plugin that gives Hermes a voice, a face, and a watch."
2. "It answers out loud in about three seconds, with no model round trip for the weather path."
3. "The mouth is driven by real audio — kill the stream and it stops dead."
4. "It reconnects by itself. I did nothing."
5. "Sessions are real folders: 'the project I started on Tuesday' opens Tuesday's work."
6. "Any model, local or hosted. Search it, pin five, and the watch cycles them in order."
7. "Pair a watch in four digits. Same agent, same session, from your wrist."

---

## 3. Before you upload

- [ ] Video is under **90 seconds** and the first frame already shows the product, not a title card.
- [ ] Captions are burned in; the video still makes sense muted.
- [ ] The version pill in the video matches the SHA you pin in the catalog PR.
- [ ] Every screenshot is from the **same** build as the video.
- [ ] Nothing on screen shows a token, a pairing code that is still valid, a private path you would
      not publish, or a notification with someone's name in it.
- [ ] `assets/screenshots/` holds exactly the five files above, and the README references them.

## 4. If something is missing on the day

| Problem | Do this instead |
|---|---|
| No microphone | Skip the spoken beats, keep the typed question and the **spoken answer** — the reply audio comes from the hub, so the voice still plays. Say "asking by text; it still answers out loud." |
| No watch and no simulator | Cut the 1:10 beat entirely. The video is still complete without it; a broken beat is worse than a missing one. |
| Hub will not stay up | Record the reconnect beat last, so a crash does not cost the earlier takes. |
| Model list empty | Check `/hermes-models` in Settings; pick "Hermes default". An empty picker on camera reads as a broken product. |
