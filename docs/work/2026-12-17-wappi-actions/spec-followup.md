# T4 follow-up and T5b backend: requirements (coordinator brief, 2026-12-18)

Record: Orca task `task_7f109cbb55fa`. Adds to `spec.md` (D3, D4b, D8); where they differ, this file wins.

1. No leftover limits from T4:
   - a. A client without `actions_v1` gets a working link for alerts: add the `alerts` link key (and any key a write-tool answer needs) so Wappi can point the user to the page.
   - b. A viewer may set their own notification preferences (a per-user row, not home data). Only home-data writes (`needs` has `writable`) are closed to viewers, as the contract registry says.
   - c. `start_plan`/`stop_plan` keep `writable`; the contract registry states it and a test pins it.
2. `POST /copilot/voice/classify-reply`. In: transcript, the pending action id, a locale hint. Out: `{label: confirm|cancel|modify|unclear, confidence, modify_hint?}`. The model gets only the transcript and that one action's server-rendered preview: no tools, no history, output forced to the schema. Consent `wappi` and membership checked; counted in `_voice_quota`; transcript PII-masked like chat; an empty or garbage transcript returns `unclear` without an LLM call; never executes anything (the client calls confirm). Language-agnostic (D4b). `confirm` is actionable only for kinds the registry marks undoable; otherwise it is downgraded to `needs_tap`.
3. Eval harness: `voice-reply-cases.md` as a runnable eval through the real configured model, printing a confusion table and latency, failing on any confirm-error (confirm predicted where cancel, modify or unclear was expected). Numbers in `review.md`.
4. Live end-to-end confirm on the dev stack with a throwaway user or full clean-up: propose a watch, confirm, check the row, undo, check the row. Evidence in `review.md`.

## Areas of concern

- Old clients validate link keys against a fixed enum and drop a links widget they cannot read (the answer stays). An `alerts` link reaches users once the clients add the key.
- A confidence threshold for confirm (0.8) is set server-side; the client still owns the reply window and backchannel handling.
- Usage of the classifier is added to the proposal's answer (`ai_message.usage.voice_reply`), not a new table.
