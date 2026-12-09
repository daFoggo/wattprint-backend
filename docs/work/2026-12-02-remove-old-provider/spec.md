# Spec

Approval: delegated. Base: backend 8aec32d, web 333bf0b. Lane L: two repos, consent wording.

## Requirements

1. Backend code, settings, compose, .env.example and scripts hold no endpoint, key or model. `.env` is not touched: a leftover key or an old provider name in `COPILOT_LLM_ORDER` must not break startup or chat.
2. Chat and embeddings use OpenRouter. The provider list, cooldown and handover code stay: they are the circuit breaker, tested with a second fake provider.
3. `POST /copilot/voice/transcribe` and `GET /copilot/messages/{id}/speech` stay in the API. After their present checks (sign-in, consent, quota, type, size, ownership) they answer 503 `voice_unavailable`. Nothing leaves WattPrint and nothing is written to the outbound log. A reading already kept still plays.
4. Web: the microphone, voice-mode and read-aloud controls stay visible. Using one shows "voice is suspended" in vi and en, with no microphone prompt, consent dialog or request. Voice mode still opens and shows Wappi, with its talk control disabled.
5. Consent and legal text name the former provider as no current recipient, in vi and en. `CONSENT_VERSION` changes with the wording, on both sides if the web holds a copy. Past outbound-log rows keep their old label, and what was sent before is still disclosed as past.

## Areas of concern

- Bumping the version asks every user for consent again.
- Privacy text must stay true for data already sent to the former provider.
- `packages/ui/src/components/{hairline,ui}` is vendored: not edited.
- No map file is configured.
