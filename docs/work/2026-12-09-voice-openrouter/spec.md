# Voice on OpenRouter, one consent, live speech (lane M)

Record: none. Scope (all uncommitted since HEAD in this repo):
- Replace the retired TTS/STT vendor with OpenRouter (STT microsoft/mai-transcribe-2.5, TTS microsoft/mai-voice-2.1-flash); no mention of the old vendor anywhere.
- One consent purpose `wappi` covers chat and voice (backend routes check it; web shows one dialog).
- STT accepts wav/ogg/mp4/mpeg only; the browser converts its WebM recording to 16 kHz mono WAV before upload; backend answers 422 `audio_type_unsupported` for webm.
- Requests carry `provider: {zdr: true, data_collection: "deny"}`.
- Live speech: voice mode cuts sentences from the SSE token stream and voices each via new `POST /copilot/voice/speak {text, lang}` (MP3 stream, consent `wappi`, text <= 1500 chars, voice quota 60/min per user), joined in order into a MediaSource-backed audio element; falls back to the stored-answer speech URL when MSE is unsupported or no sound came.
- Voice mode is continuous (listens again after Wappi finishes), silence 700 ms.
- Earlier UI fixes: Wappi bubble width, mic error panel, plan-history link, 5 alerts per page, SMTP.

Areas of concern: abuse/cost of /voice/speak (quota, size); privacy (consent gate, ZDR flags, no text logged); stream cancellation when the listener leaves; sentence cutting on Vietnamese numbers; MSE edge cases (Safari excluded); race between queue end and abort; mic left open in continuous mode on unmount.