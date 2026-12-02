# Job 06 — first run that explains itself

Repo `C:/Users/Argo/work/hail-final`, branch `wrist`. Python: `./.venv-test/Scripts/python.exe`.

## Problem
A judge installs the plugin and opens the pane. Nothing tells them what to do next, and the setup
check (`setup_check.run_checks`, already served at `GET /setup-check`) is buried rather than being the
first thing they see.

## What to do
1. Read `plugin/hail_hermes/desktop/plugin.js` (the pane's top-level layout and tabs) and
   `plugin/hail_hermes/setup_check.py`.
2. On first open — no paired device, or any failing check — show a single card at the top:
   - one plain sentence per failing check saying what is wrong,
   - the exact next action ("Tap 'Let my watch connect', then type the code shown here").
3. Every check must have three states (ok / action needed / unknown), and "unknown" must never be
   painted green. A check that cannot run says so.
4. When everything passes, the card disappears — no permanent banner.
5. Add a test that `GET /setup-check` marks each check with its state, and that an unrun check is not
   reported as ok.

## Edit only
`plugin/hail_hermes/desktop/plugin.js`, `plugin/hail_hermes/setup_check.py`,
`plugin/tests/test_setup_check.py`.

## Accept when
```bash
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
./.venv-test/Scripts/python.exe tools/audit_dashboard.py | grep setup-check
```
Passes, and the route returns per-check states. Say plainly in your summary that the pane itself is
unverified unless you opened it — a route test is not a screenshot.
