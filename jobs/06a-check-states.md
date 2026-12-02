# Job 06a — setup checks must say ok / action / unknown

Repo `C:/Users/Argo/work/hail-final`. Python `./.venv-test/Scripts/python.exe`.

## One behaviour
Every entry from `GET /setup-check` carries a state, and an unrun check is never reported as ok.

## Do
1. In `plugin/hail_hermes/setup_check.py`, give each check `state: "ok" | "action" | "unknown"` plus
   the existing detail. A check that cannot run (no hub, no device, missing dependency) is
   `"unknown"` with a one-line reason — never `"ok"`.
2. Keep the response shape otherwise compatible (`checks`, `ok` at top level).
3. One test: an unrunnable check reports `unknown`, and `ok` at top level is false when any check is
   not `ok`.

## Do not change
`plugin.js`, `hub.py`, or what the checks themselves test.

## Accept
```bash
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
./.venv-test/Scripts/python.exe tools/audit_dashboard.py | grep setup-check
```
Suite passes; the route still answers and each check has a state.
