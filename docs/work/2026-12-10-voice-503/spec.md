# Voice speak: upstream failure answers 503 and is logged (lane M)

Goal: when OpenRouter `/audio/speech` fails, `POST /api/copilot/voice/speak` (and `GET /messages/{id}/speech`)
answer 503 `voice_unavailable` before any sound, and the upstream status and a truncated body are logged at warning.

Problem (observed 2026-12-10): OpenRouter returned 502 for the MAI TTS model; the dashboard got HTTP 500, and the
upstream error body was not in the logs.

Requirements:
1. A non-2xx answer from `/audio/speech` before the first audio byte raises `VoiceUnavailableError` (503 via the
   routes' existing first-piece read), never another exception.
2. The warning log line names the status and holds at most 300 characters of the upstream body; no API key.
3. A failure after sound has started still ends the stream cleanly (existing route handling), logged.
4. No change to the TTS model or settings; copilot service files and tests only.

Areas of concern:
- Whether reading the error body can itself fail or hang (it runs under the same client timeout).
- Whether the second piece (voiced in a background task) hits the same path.
