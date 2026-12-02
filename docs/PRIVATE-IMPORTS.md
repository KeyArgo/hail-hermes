# Private imports used by the Hermes plugin

`hermes plugins validate` warns about imports into hermes internals. All are
loaded lazily inside functions, so import errors surface at first use.

| Import | Where (file:line) | Used for | If gone | Fallback? |
|---|---|---|---|---|
| `tools.transcription_tools.transcribe_audio` | `plugin/hail_hermes/audio.py:239`, `hermes_voice.py:19,51` | Core STT for push-to-talk and voice pipeline | Voice input dies: no transcriptions | `hermes_voice.py:19` (try/except ImportError in `hermes_available()`); `audio.py:239` / `hermes_voice.py:51` lazy-load, no except around call |
| `tools.tts_streaming.resolve_streaming_provider` | `plugin/hail_hermes/hermes_voice.py:20,96` | Picks streaming TTS backend for HermesTTS | TTS falls to non-streaming path or fails | `:20` in `hermes_available()` (ImportError caught); `:96` lazy, no catch |
| `tools.tts_tool._load_tts_config` | `plugin/hail_hermes/hermes_voice.py:21,97` | Loads TTS config (voice/model settings) | TTS can't resolve provider/voice | `:21` in `hermes_available()`; `:97` lazy, no catch |
| `tools.tts_tool.text_to_speech_tool` | `plugin/hail_hermes/hermes_voice.py:21,97` | Actual speech synthesis call | No audio out; TTS errors | `:21` in `hermes_available()`; `:97` lazy, no catch |
| `hermes_cli.web_routers.audio._audio_file_to_pcm` | `plugin/hail_hermes/hermes_voice.py:74` | Decodes arbitrary audio files (mp3/ogg/etc) to PCM for playback | Falls back to WAV-only decode; mp3/ogg raise `TTSError("ffmpeg_needed")` | **Yes** — full `try/except` + manual WAV parse + format sniffing (`hermes_voice.py:72-91`) |
| `agent.auxiliary_client.call_llm` | `plugin/hail_hermes/quick.py:196` | LLM streaming backend for quick-reply model | Chat responses never generate; stream stays empty | Lazy import; call wrapped in `try/finally` for cleanup, but **no fallback model** if import fails |

**Summary:** every import is deferred to call time (no module-level breakage).
Only `hermes_voice.py:72-91` (`_audio_file_to_pcm`) has a real functional
fallback; `hermes_available()` reports capability but call sites themselves
assume the import worked.
