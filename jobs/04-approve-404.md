# Job 04 — the approve button that says "404: detail not found"

Repo `C:/Users/Argo/work/hail-final`, branch `wrist`. Python: `./.venv-test/Scripts/python.exe`.

## Problem
The owner typed code `1421` into the pane, pressed Approve, and got **"404: detail not found"**. It
has not been reproduced since. Every other pairing path works (verified: challenge → approve by
`match_code` → token → welcome).

## What to do
1. Read the pane's approve path (`plugin/hail_hermes/desktop/plugin.js`, `ctx.rest('/approve'`, the
   `approve-self` call and the question-list handler) and the hub's pending-pair handling
   (`Hub._pair`, `Hub._pair_decide`).
2. Enumerate how a request can be approved when the pending entry is **gone**: expired (300 s),
   already approved, replaced by a newer attempt, or the hub restarted mid-pair. Write a test per
   case that pins the current behaviour.
3. Make every one of those cases return a sentence a person can act on — "That code has expired, ask
   the watch to show a new one" — never a bare transport error, and never a 404 page.
4. If a pane route can 404 on a path the pane still calls, fix the route or the caller; do not leave a
   call that can only fail.

## Edit only
`plugin/hail_hermes/hub.py` (pending-pair paths), `plugin/hail_hermes/desktop/plugin.js` (the approve
handler and its error display), `plugin/tests/test_pairing.py`.

## Accept when
```bash
./.venv-test/Scripts/python.exe -m pytest plugin/tests/test_pairing.py -q | tail -1
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
```
Passes, and there is a test named for the expired-code case that asserts the message is human.
If you believe the 404 came from somewhere else, say where with file:line and prove it with a test.
