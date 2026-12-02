# Job 05a — make the spoken text speakable

Repo `C:/Users/Argo/work/hail-final`. Python `./.venv-test/Scripts/python.exe`.

## One behaviour
Text handed to the TTS engine must have no markdown, and common abbreviations must be expanded.

## Do
In `plugin/hail_hermes/hermes_voice.py`, add a small pure function `speakable(text: str) -> str`:
- remove `**`, `__`, backticks, leading `#`, `>` and table pipes;
- expand `e.g.`, `i.e.`, `etc.`, `vs.`, `&` into words;
- collapse whitespace.
Call it once, where text enters synthesis. Do not put it in the hub.

## Do not change
Voice ids, rate, sample rate, caching, or anything in `hub.py`.

## Accept (paste the real output)
```bash
./.venv-test/Scripts/python.exe -c "import sys;sys.path.insert(0,'plugin');from hail_hermes.hermes_voice import speakable as s;print(repr(s('**On it.** Use `ffmpeg`, e.g. with -r, etc.')))"
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
```
The printed string must contain no `*`, no backtick, and must say "for example".
