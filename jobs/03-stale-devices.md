# Job 03 — stop leaving phantom watches behind

Repo `C:/Users/Argo/work/hail-final`, branch `wrist`. Python: `./.venv-test/Scripts/python.exe`.

## Problem
`hermes hail devices` shows 14 dead entries (`feature-check`, `feature-quick`, old `sim` probes).
`tools/feature_check.py` pairs a device on every run and never revokes it; nothing prunes old
offline devices. A judge who runs the check once can watch the list grow, and the pane renders all of
them.

## What to do
1. Read `tools/feature_check.py` (pairing section) and the device store
   (`plugin/hail_hermes/store.py`, `devices.json`).
2. Make `feature_check.py` revoke the device it created, in a `finally`, even on failure.
3. Add a bounded prune in the hub or store: devices that are **offline**, were **never seen in the
   last 7 days** and are **sim/test kinds** can be dropped. Do not prune a real watch; never prune a
   device that is currently connected.
4. Expose nothing new in the UI. This is cleanup, not a feature.
5. Tests: a fresh check run leaves the device count unchanged; a 30-day-old sim device is pruned; a
   30-day-old `wear` device is kept.

## Edit only
`tools/feature_check.py`, `plugin/hail_hermes/store.py` (and its tests), no other module.

## Accept when
```bash
hermes hail devices | wc -l                # before
./.venv-test/Scripts/python.exe tools/feature_check.py >/dev/null 2>&1 || true
hermes hail devices | wc -l                # after: same number
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
```
The two counts match and the suite passes.
