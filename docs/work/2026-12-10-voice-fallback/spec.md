# TTS fallback to ElevenLabs (lane M)

Goal: Wappi keeps speaking when the main TTS model is down. On 2026-12-10 every Azure-hosted MAI voice answered 502
for hours. `microsoft/mai-voice-2.1-flash` has a single provider (Azure), so OpenRouter has nothing to route to.

Decision (user, 2026-12-10): fallback `elevenlabs/eleven-flash-v2.5`, chosen over Gemini Flash Lite TTS because it
returns MP3, so the reading pipeline (frame joining, streaming) stays the same. Measured under the ZDR filter: first
sound in 0.5s, list price $40 per 1M characters (MAI: $15). Voice `george`, accepted by ear for Vietnamese and English.

Requirements:
1. When the main model fails before the first audio byte of a reading's first piece, that piece and every later
   piece of the reading are voiced by the fallback model and voice. A reading never mixes two voices.
2. A later piece that fails after the reading started keeps today's behavior (the reading ends, nothing kept).
3. When both fail, the answer is 503 `voice_unavailable`, as today.
4. A reading kept by `GET /messages/{id}/speech` records the model/voice it was actually read in (`Speech.voice`).
   A fallback reading is not kept, so once the main voice is back the answer is read in it again (owner decision
   after R1, 2026-12-10: during an outage each replay is paid again).
7. When a fallback is behind it, the main voice must deliver its first chunk within `START_S` (5 s; MAI is about
   0.7 s), else the reading goes to the fallback instead of waiting for the 30 s client timeout (owner decision
   after R1).
5. The fallback is set in settings (`openrouter_tts_fallback_model`, `openrouter_tts_fallback_voice`); an empty
   model turns it off. The same privacy routing (ZDR, no data collection) applies.
6. The switch is logged at warning with both model names.

Areas of concern:
- Each `/voice/speak` request tries the main model first, so during an outage every request pays one failed call
  (fast 502, not billed as far as we know) before the fallback.
- The web player joins the streams of several `/voice/speak` requests; consecutive requests can be in different
  voices and MP3 sample rates if MAI flaps.
- Starting the second piece's voicing now waits for the first piece's first chunk (to know which voice won).
