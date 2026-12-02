// Renders the REAL pane bundle in headless Chrome and writes the screenshots the README shows.
//
// Why this exists: the pane is real JavaScript and the stand-in SDK is the same one the jsdom harness
// drives, so a browser can paint it. That gives honest pixels — the bundle that ships, the tabs that
// exist, the states the code produces — without pretending a designer drew a mockup.
//
// Why it talks CDP directly: `chrome --headless --screenshot` shoots the moment the page loads, so a
// tab switched after load raced the capture and produced four files with two distinct hashes. The
// obvious fix is a browser driver, but puppeteer's tree carried five advisories (four high) into this
// repository, and a screenshot tool is not worth that. Node has a WebSocket and `fetch` built in, so
// this drives DevTools itself: navigate, click, wait for the paint, capture. No dependencies at all
// beyond the bundler.
//
// What it is NOT: the Hermes desktop shell. The surrounding window, the left rail and the docking are
// the host's, so these images carry no fake chrome. assets/screenshots/README.md says so.
//
// Usage: node shot.mjs <repo root> [out dir]      (needs: npm install in this folder)

import { build } from 'esbuild'
import { execFileSync, spawn } from 'node:child_process'
import { mkdirSync, writeFileSync, existsSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { tmpdir } from 'node:os'
import { mkdtempSync, rmSync } from 'node:fs'

const here = dirname(fileURLToPath(import.meta.url))
const repo = resolve(process.argv[2] || join(here, '..', '..'))
const out = resolve(process.argv[3] || join(repo, 'assets/screenshots'))
mkdirSync(out, { recursive: true })

// Chrome is looked for on both platforms: the repo is developed on Windows as well as Linux, and a
// harness that only knows /usr/bin is a harness half the contributors cannot run.
const CHROME = [
  process.env.HAIL_CHROME,
  '/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', '/usr/bin/google-chrome-stable',
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].filter(Boolean).find(p => existsSync(p))
if (!CHROME) { console.error('no chrome/chromium found — set HAIL_CHROME to a browser binary'); process.exit(1) }

const version = (/^version:\s*"?([^"\n]+)"?/m.exec(readFileSync(join(repo, 'plugin.yaml'), 'utf8')) || [, '0.0.0'])[1].trim()
const dist = join(here, 'dist')
mkdirSync(dist, { recursive: true })

// Copy to `.mjs` before bundling: esbuild decides module-vs-script from the nearest package.json, and a
// `.js` file in this repo is treated as CommonJS — which double-wraps the ESM default export and
// leaves `plugin.register` undefined at runtime. The harness does the same thing.
const pluginMjs = join(dist, 'plugin.mjs')
writeFileSync(pluginMjs, readFileSync(join(repo, 'plugin/hail_hermes/desktop/plugin.js')))

const bootMjs = join(dist, 'boot.mjs')
{
  const stubSrc = readFileSync(join(repo, 'tools/pane_stub/main.mjs'), 'utf8')
  const cannedSrc = stubSrc.slice(stubSrc.indexOf('const CANNED'), stubSrc.indexOf('const ctx'))
  const CANNED = new Function('const NOW = Date.now() / 1000;' + cannedSrc + '\nreturn CANNED')()
  const sha = execFileSync('git', ['-C', repo, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim()
  const date = execFileSync('git', ['-C', repo, 'log', '-1', '--format=%cI'], { encoding: 'utf8' }).trim()
  // Two overrides, so the images show a machine in the state the README describes: a paired watch, and
  // the build stamp of the tree being photographed.
  CANNED['/v1/version'] = {
    version, commit: sha, commit_short: sha.slice(0, 8),
    commit_date: date, built_at: date, channel: 'dev', dirty: false, source: 'git',
  }
  CANNED['/status'].devices = [{ id: 'gw-pane', name: 'Galaxy Watch', model: 'SM-R960' }]
  // The setup card asks the hub what is installed; the shape is {ok, checks:[{id,state,ok,message}]}
  // and a photographed machine should be a set-up machine, not one missing ffmpeg.
  CANNED['/setup-check'] = {
    ok: true,
    checks: [
      { id: 'hermes', state: 'ok', ok: true, message: 'Hermes found.', fix: '' },
      { id: 'ffmpeg', state: 'ok', ok: true, message: 'ffmpeg is installed.', fix: '' },
      { id: 'voice', state: 'ok', ok: true, message: 'A voice is configured.', fix: '' },
    ],
  }
  // Without a ws_url the pane never opens a socket, so "Connected" could never be reached.
  CANNED['/status'].ws_url = 'ws://127.0.0.1:8767/pocket'
  CANNED['/status'].mirror = { ...(CANNED['/status'].mirror || {}), screen: 'ready', device: 'Galaxy Watch' }
  const template = readFileSync(join(here, 'boot.template.mjs'), 'utf8')
  writeFileSync(bootMjs, template.replace('__CANNED__', JSON.stringify(CANNED, null, 2)))
}

await build({
  entryPoints: [bootMjs],
  bundle: true,
  format: 'iife',
  outfile: join(dist, 'app.js'),
  jsx: 'automatic',
  loader: { '.js': 'jsx' },
  define: { 'process.env.NODE_ENV': '"production"' },
  alias: {
    '@hermes/plugin-sdk': join(repo, 'tools/pane_stub/sdk-stub.mjs'),
    react: join(here, 'node_modules/react'),
    'react-dom': join(here, 'node_modules/react-dom'),
    'react-dom/client': join(here, 'node_modules/react-dom/client'),
  },
  // The stand-in boot imports the bundle by its absolute app path; esbuild will not take a leading
  // slash in an alias name, so resolve it through a plugin instead.
  plugins: [{ name: 'repo-absolute', setup(b) { b.onResolve({ filter: /^\/plugin\// }, () => ({ path: pluginMjs })) } }],
  logLevel: 'warning',
})

writeFileSync(join(dist, 'host.html'), `<!doctype html>
<meta charset="utf-8">
<title>Hail Hermes — pane render</title>
<style>
  html, body { margin: 0; height: 100%; background: #0b0f17; }
  body { font: 14px/1.5 ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
         color: #e8ecf4; -webkit-font-smoothing: antialiased; }
  #statusbar { display: none; }
  #app { height: 100%; }
</style>
<div id="statusbar"></div>
<div id="app"></div>
<script src="./app.js"></script>
`, 'utf-8')

// ── Chrome, driven through DevTools ────────────────────────────────────────────────────────────────
// A fresh profile per run. A fixed one leaves a SingletonLock behind when a previous run is killed,
// and the next Chrome then exits before it ever opens a DevTools port.
const profile = mkdtempSync(join(tmpdir(), 'pane-shot-'))
const chrome = spawn(CHROME, [
  '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--hide-scrollbars',
  '--force-device-scale-factor=2', '--window-size=1240,780',
  '--user-data-dir=' + profile, '--remote-debugging-port=0',
  // A machine with a working mic must not be photographed wearing the mic warning.
  '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
  'about:blank',
], { stdio: ['ignore', 'ignore', 'pipe'], detached: true })

const endpoint = await new Promise((resolveEnd, rejectEnd) => {
  let buf = ''
  const timer = setTimeout(() => rejectEnd(new Error('chrome did not open a devtools port')), 20000)
  chrome.stderr.on('data', d => {
    buf += String(d)
    const m = /DevTools listening on (ws:\/\/\S+)/.exec(buf)
    if (m) { clearTimeout(timer); resolveEnd(m[1]) }
  })
})
const port = new URL(endpoint).port
const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()
const page = targets.find(t => t.type === 'page')
if (!page) throw new Error('no page target')

const ws = new WebSocket(page.webSocketDebuggerUrl)
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j })
let id = 0
const pending = new Map()
const events = []
ws.onmessage = ev => {
  const msg = JSON.parse(ev.data)
  if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id) } else events.push(msg)
}
const send = (method, params = {}) => new Promise(resolveSend => {
  const myId = ++id
  pending.set(myId, resolveSend)
  ws.send(JSON.stringify({ id: myId, method, params }))
})

await send('Page.enable')
await send('Runtime.enable')

const waitForPaint = async () => {
  const started = Date.now()
  while (Date.now() - started < 15000) {
    const r = await send('Runtime.evaluate', {
      expression: `JSON.stringify({ ready: !!window.__READY, tabs: [...document.querySelectorAll('[role=tablist] button')].map(b => b.textContent.trim()) })`,
      returnByValue: true,
    })
    try {
      const state = JSON.parse(r.result?.result?.value || '{}')
      if (state.ready && state.tabs?.length) return state.tabs
    } catch {}
    await new Promise(r => setTimeout(r, 150))
  }
  throw new Error('the pane never finished mounting')
}

// Four frames, each one a real pane state. A pairing-banner frame is not here on purpose: the banner
// is rendered from the pane's polled `pending` list, and a fixture cannot stand in for a watch that is
// actually asking to join. Capturing it needs a live hub and the simulator, so it is documented as
// outstanding rather than faked.
const TABS = [
  ['01-talk.png', 'Talk', ''],
  ['02-sessions.png', 'Sessions', ''],
  ['03-character.png', 'Character', ''],
  ['04-settings.png', 'Settings', ''],
]

const base = 'file://' + join(dist, 'host.html')
for (const [file, tab, extra = ''] of TABS) {
  await send('Page.navigate', { url: `${base}?tab=${encodeURIComponent(tab)}${extra}` })
  await new Promise(r => setTimeout(r, 900))
  const tabs = await waitForPaint()
  if (!tabs.includes(tab)) throw new Error(`no tab named ${tab} (have: ${tabs.join(', ')})`)
  // Click, then give React one frame plus the layout it triggers before capturing.
  await send('Runtime.evaluate', {
    expression: `[...document.querySelectorAll('[role=tablist] button')]
      .find(b => b.textContent.trim() === ${JSON.stringify(tab)})?.click(); true`,
    returnByValue: true,
  })
  await new Promise(r => setTimeout(r, 900))
  const shot = await send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false })
  const data = shot.result?.data
  if (!data) throw new Error(`empty screenshot for ${tab}`)
  writeFileSync(join(out, file), Buffer.from(data, 'base64'))
  console.log('wrote', file, '←', tab)
}

ws.close()
try { process.kill(-chrome.pid, 'SIGKILL') } catch { try { chrome.kill('SIGKILL') } catch {} }
try { rmSync(profile, { recursive: true, force: true }) } catch {}
console.log('done →', out)
