# Job 05c — split long answers into sentences for speech

Repo `C:/Users/Argo/work/hail-final`. Python `./.venv-test/Scripts/python.exe`.

## One behaviour
A long reply is spoken as separate sentences with a short gap, instead of one flat run-on.

## Do
1. In `plugin/hail_hermes/hermes_voice.py` add `split_sentences(text: str) -> list[str]`: split on
   `.`, `!`, `?` followed by a space or end, keep abbreviations joined (`e.g.`, `Dr.`, `3.5`),
   drop empty pieces, never exceed 6 pieces (join the remainder).
2. Speak pieces in order with a ~120 ms silent gap between them.
3. Test: three sentences in → three pieces out; `3.5 degrees` stays whole; one sentence → one piece.

## Do not change
Voice ids, rate, markdown cleaning, `hub.py`, or the audio format.

## Accept
```bash
./.venv-test/Scripts/python.exe -c "import sys;sys.path.insert(0,'plugin');from hail_hermes.hermes_voice import split_sentences as s;print(s('It is 3.5 degrees. Clear skies! Stay warm.'))"
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
```
Output lists three pieces and keeps `3.5` intact; suite passes.
