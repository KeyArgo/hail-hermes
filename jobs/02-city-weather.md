# Job 02 — weather for a city you name

Repo `C:/Users/Argo/work/hail-final`, branch `wrist`. Python: `./.venv-test/Scripts/python.exe`.

## Problem
"what's the weather today" answers from the home town (`home_place` in settings). `"what is the
weather in Denver right now?"` returned **nothing** in a live probe. The weather path passes
`home_place` regardless of what the question names, and if the sentence comes back empty the turn
falls through to the agent.

## What to do
1. Read `plugin/hail_hermes/weather.py` and `Hub._answer_weather` in `plugin/hail_hermes/hub.py`.
2. Extract a place name from the question (`in Denver`, `for Colorado Springs`, `Denver weather`).
   Keep it conservative: a false positive must not swallow a non-weather question — the existing
   `is_weather_question` guard stays as the first gate.
3. If a place is named, geocode it (same Open-Meteo client already used for `detect_home_place`) and
   answer for that place, saying the place name in the sentence.
4. Failure must degrade, never hang: unknown place or a slow geocode returns `False` so the agent
   answers. No new network call on the hot path without a short timeout.
5. Add tests: named city answers for that city; nonsense place falls through; "what is the weather
   model?" is still not treated as weather.

## Edit only
`plugin/hail_hermes/weather.py`, `Hub._answer_weather` in `plugin/hail_hermes/hub.py`, and
`plugin/tests/test_weather.py`.

## Accept when
```bash
./.venv-test/Scripts/python.exe -m pytest plugin/tests/test_weather.py -q | tail -1
./.venv-test/Scripts/python.exe -m pytest plugin/tests -q | tail -1
```
Both pass, and the new test asserts the *spoken sentence names the city asked about*, not merely that
a sentence came back.
