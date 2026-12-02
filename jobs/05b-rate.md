# Job 05b — a calmer speaking rate, set in one place

Repo `C:/Users/Argo/work/hail-final`. Python `./.venv-test/Scripts/python.exe`.

## One behaviour
edge-tts is asked for a slightly slower rate by default, and a settings key can change it.

## Do
1. In `plugin/hail_hermes/settings.py` add key `voice_rate`, default `"-5%"`, validated as a string
   matching `^[+-][0-9]{1,2}%$`; anything else raises ValueError.
2. In `plugin/hail_hermes/hermes_voice.py` pass that rate to the edge-tts call, read from settings
   once per synthesis (cheap), not hardcoded at the call site.
3. One test that a bad value is refused and that the default is applied.

## Do not change
Voice ids, sample rate, text cleaning, or `hub.py`.

## Accept
```bash
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
grep -n "voice_rate" plugin/hail_hermes/hermes_voice.py plugin/hail_hermes/settings.py
```
Suite passes and the key appears in both files.
