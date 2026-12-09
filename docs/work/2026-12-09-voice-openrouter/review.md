# Review (lane M) - backend
R1 base 1d8315b4396f25c0b6cc89f3802f782b1a7be274, Snapshot 15e8a64c059e14f69df7d6c027218dd9f267e4ca. Verdict R1: fix 1, 2.
1 Should: CONSENT_VERSION bump cancels everyone's email consent -> fixed: restored "2026-12-02" (one value for all purposes; wording of wappi widened to voice without re-asking; email must not stop).
2 Should: no test for early stop / failing later piece -> fixed: three tests in test_copilot_voice.py (listener leaves cancels piece ahead; later piece fails raises VoiceUnavailable; non-JSON 200).
3 Minor: docs say voice suspended -> docs agent updating.
4 Minor: whitespace/symbol text -> fixed: strip_whitespace in SpeakIn; /voice/speak answers 422 text_empty when nothing to read.
5 Minor: non-JSON 200 crashed transcribe -> fixed (ValueError -> VoiceUnavailableError).
Ruling: /voice/speak reads any text a member sends (free TTS) - kept: spec chose it; guarded by consent, 1500 chars, 60/min per user; cost if wrong: a member spends the shared OpenRouter budget up to that cap.