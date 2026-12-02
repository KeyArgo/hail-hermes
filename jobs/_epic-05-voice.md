# Job 05 — voice that does not sound like a phone menu

Repo `C:/Users/Argo/work/hail-final`, branch `wrist`. Python: `./.venv-test/Scripts/python.exe`.

## Problem
The owner's words: *"voice sounds unnatural, not like ChatGPT."* Only edge-tts is available on this
machine (no OpenAI, no ElevenLabs key — do not propose one). Both characters are now distinct and
verified (`en-US-GuyNeural` for Hermes, `en-US-AriaNeural` for Nous), but nothing else was tuned.

## What to do
1. Read `plugin/hail_hermes/hermes_voice.py` (the edge path) and `Hub._synthesize`.
2. Make these concrete changes, each with a reason in a comment:
   - a small negative rate (`-5%`) as the default, settable in settings, not hardcoded per call;
   - text preparation before synthesis: strip markdown (`**`, backticks, headings), expand common
     abbreviations (e.g. `e.g.`, `etc.`, `vs.`), and read numbers plainly;
   - split long answers at sentence boundaries and insert a short pause between sentences instead of
     one flat run-on;
   - keep the 16 kHz sample rate — do not chase a "human" sound with rate changes.
3. Cache **only** fixed phrases (connection/error lines). Never cache a personal answer.
4. Do not change what the agent says, only how it is voiced.

## Edit only
`plugin/hail_hermes/hermes_voice.py`, `plugin/hail_hermes/audio.py` if the splitter belongs there,
`plugin/tests/test_voice.py`.

## Accept when
```bash
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
./.venv-test/Scripts/python.exe tools/audit_watch.py | grep -E "text question|long question"
```
Passes, and both turns still produce audio. Write the three sample texts you used to
`work/jobs/05-samples.md` so a human can listen to a short, a medium and a long answer.
Do not claim it sounds human; say what changed and let the ear decide.
