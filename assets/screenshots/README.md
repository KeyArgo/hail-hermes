# Screenshots

Rendered from the bundle that ships, by [`tools/pane_shot`](../../tools/pane_shot). The plugin code is
the real one (`plugin/hail_hermes/desktop/plugin.js`), mounted in headless Chromium with the same
stand-in SDK the test harness drives, and photographed at 2× on a 1240×780 stage.

| File | Shows |
|---|---|
| `01-talk.png` | Talk: the drawn watch at READY, the paired watch's last exchange, the build pill top-right |
| `02-sessions.png` | Sessions: a session that resolves to a real folder on disk |
| `03-character.png` | Character: eight faces and the voice picker |
| `04-settings.png` | Settings: the model list, searchable, with the chosen count |

Still wanted, and not yet generated: a pairing-banner shot (a four-digit code raised by the simulator
acting as a watch) and a Settings shot with the search filtering to nothing, to show the empty state.

What the pixels are, and are not:

- **Real.** Tabs, states, buttons, the version pill and the eight faces are what the code draws.
- **Canned hub answers.** `/status`, `/sessions`, `/models` and the rest come from the same fixtures the
  harness asserts against — one paired device, a sample exchange, two soul templates. A live hub
  answers the same shapes with your own data.
- **No host chrome.** The docking, the left rail and the title bar belong to Hermes Desktop; drawing
  them here would be a mockup of somebody else's UI.

Regenerate:

```bash
cd tools/pane_shot
npm install
node shot.mjs ../..            # writes the four PNGs into this folder
```

If a feature changes, the images are one command from telling the truth again — which is the point of
generating them instead of pasting them.
