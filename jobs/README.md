# How to write a job brief (replaces jobs/05-voice.md and jobs/06-first-run.md)

The rule, learned the hard way: **a job must be finishable in ten minutes by a cheap model, or it is
not a job — it is a project.** A brief that asks for "voice quality" sends a worker down a rabbit
hole: it reads five files, tries three approaches, and an hour later nothing is verifiable.

## The shape of a good brief

- **One file.** If the fix needs two files, it is two jobs (or the second file is a test).
- **One behaviour.** "Strip markdown before speech." Not "make the voice better."
- **One accept command** whose output either passes or does not — a test name, a grep, a route probe.
- **A cap.** Every dispatch is killed at 600 s by `JOB_TIMEOUT`; a job that needs more than that is
  mis-scoped, not unlucky.
- **State what must NOT change.** Cheapest way to keep a worker from "improving" unrelated code.

## Micro-jobs, in order

| Job | One behaviour | Accept |
|---|---|---|
| `05a-speakable.md` | markdown/abbreviation cleaning before synthesis | new test in `test_voice.py` passes |
| `05b-rate.md` | default rate −5%, settable, applied in one place | test asserts the rate reaches the TTS call |
| `05c-sentences.md` | split long replies at sentence ends, short pause | test asserts a long reply becomes N utterances |
| `06a-check-states.md` | every setup check reports ok / action / unknown | route test: unknown is never ok |
| `06b-first-card.md` | pane shows the failing checks as one card | `plugin.js` renders with 3 states |

## Dispatch

```bash
bash tools/dispatch_job.sh jobs/05a-speakable.md opencode spark-ab
JOB_TIMEOUT=420 bash tools/dispatch_job.sh jobs/05b-rate.md opencode glm53-cd
```

Verify each before starting the next: a wrong micro-change is cheap to revert, a wrong big change is
an evening.
