# Plan

Approval: delegated. Tests first; watch each fail. No paid or external call.

1. Backend tests: voice routes answer 503 with no outbound row even if the old provider's API key is set in the environment; a kept reading plays; a second provider for the handover tests is a fake `llm.Provider`, not a setting; an old provider name in `COPILOT_LLM_ORDER` gives OpenRouter only. Standards: copilot.md, tests.md, data.md.
2. Backend code: app/config.py, common/outbound.py, copilot/services/{voice,llm,documents,chat}.py, docker-compose.yml, .env.example, scripts/{wappi_judges,ingest_documents}.py, README.md. In voice.py keep `spoken`, `pieces`, `frames` and the streaming order; `transcribe` and `_voice` raise VoiceUnavailableError; `kept_speech` takes the newest reading in any voice. Standards: copilot.md.
3. Web tests then code: `VOICE_SUSPENDED` in apps/dashboard/features/copilot/voice.ts, used by copilot-composer.tsx, voice-mode.tsx, copilot-message.tsx; messages vi and en; apps/web legal messages. Standards: dashboard-data.md, i18n.md, ui.md.
4. Proof: backend pytest files above then the whole suite once; web `pnpm check`; a search for the old provider name leaves only history labels, past-disclosure text and their tests.

Risk: suspended controls that still ask for the microphone. Risk: consent version drift between the repos.
