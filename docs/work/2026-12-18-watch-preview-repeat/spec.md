# create_watch preview carries `repeat`

Record: coordinator mail msg_372f5ececb1c (Wappi actions, Phase 2 follow-up).

Goal: the create_watch confirm card (Next, Expo) shows whether the alert repeats, next to `last_day`.

Requirements
1. Core `create_watch` tool output (dry run and save) includes `repeat` (bool) from the watch row.
2. Copilot `_draft_create_watch` preview includes `repeat`: energy's value; when energy omits it, the args value, default true.
3. The contract schema documents the create_watch preview keys including `repeat`; `contract.schema.json` regenerated.
4. Tests seen failing first.

Areas of concern: `preview` stays an open dict (typing it per kind is out of scope); cancel_watch also uses `_watch_view` and now carries `repeat` in its data, harmless.
