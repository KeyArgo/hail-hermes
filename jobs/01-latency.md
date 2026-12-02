# Job 01 — make the latency number honest

Repo `C:/Users/Argo/work/hail-final`, branch `wrist`. Python: `./.venv-test/Scripts/python.exe`.

## Problem
Two measurements disagree about how fast the watch answers. The audit client reports *first audio at
8–11 s* for a simple question while `hub.log` reports `first_audio=2.5–3.8 s` for the same turns. A
demo cannot ship on two numbers, and "time to finish speaking" is not latency.

## What to do
1. Read `tools/audit_watch.py` (`turn()`) and `plugin/hail_hermes/hub.py` (grep `turn timing`).
2. Decide which clock is wrong and fix that one — do not paper over it by loosening a tolerance.
   Note that the audit includes connection/queueing before the turn starts, and the hub may start its
   clock later; state clearly in a comment which spans are being measured.
3. Make the audit print `first_text` and `first_audio` separately, next to the hub's own numbers for
   the same turn, so the two can be compared in one screen.
4. Do not change product behaviour to make a number look better.

## Edit only
`tools/audit_watch.py` and, if a comment is genuinely needed, `plugin/hail_hermes/hub.py`.

## Accept when (run these yourself and paste the output)
```bash
./.venv-test/Scripts/python.exe tools/audit_watch.py | grep -E "text question|weather question"
grep "turn timing" /c/Users/Argo/AppData/Local/hermes/hail-hermes/hub.log | tail -3
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
```
Same turn must show audit and hub `first_audio` within 0.5 s of each other, and 314+ tests pass.
If they cannot be reconciled, say why in one paragraph instead of inventing a fix.
