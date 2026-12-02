# pane_shot

Screenshots of the panel, generated from the panel.

`tools/pane_jsdom` proves the pane behaves; this folder proves it *looks* like something, and produces
the images in [`assets/screenshots/`](../../assets/screenshots) without anybody pasting a picture that
goes stale the next time a colour changes.

```bash
npm install
node shot.mjs ../..                 # → assets/screenshots/*.png
node shot.mjs ../.. /tmp/shots      # → somewhere else
```

It bundles `plugin/hail_hermes/desktop/plugin.js` together with the stand-in SDK
(`tools/pane_stub/sdk-stub.mjs`) and the canned hub answers from `tools/pane_stub/main.mjs`, opens the
result in headless Chromium through `puppeteer-core`, and screenshots the routed page at 2×.

Three details worth knowing before you change anything here:

- **The bundle is copied to `.mjs` before bundling.** esbuild decides module-vs-script from the nearest
  `package.json`, and a `.js` file in this repo is treated as CommonJS, which double-wraps the ESM
  default export and leaves `plugin.register` undefined at runtime.
- **Interop is spelled out.** The boot imports the plugin as a namespace and unwraps `.default` once,
  rather than trusting the bundler's default-import binding.
- **The socket is faked, and labelled as such.** A page opened from `file://` has no hub behind it;
  `FakeSocket` answers `welcome` and `state` so the pane renders its connected state. The README's
  screenshot note says the hub data is canned.

Node 20+, Chrome or Chromium installed, no network needed after `npm install`.
