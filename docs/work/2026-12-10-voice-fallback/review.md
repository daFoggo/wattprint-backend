# Review: TTS fallback to ElevenLabs (lane M)

Base: 839ca66389e6dc54ba305d4a2c65330126edd539 (snapshot of a dirty tree. The 2026-12-10-voice-503 fix and
`docs/writing-standard.md` were already uncommitted and stay out of this review)
R1 package snapshot: aecc13aefab2cdc0a416393ee53429593de30934
Budget: R1 full and up to 2 scoped rounds. Used: all three (R1, R2, R3).

## R1 (full, opus): fix 1

- **Should:** the privacy docs, rule card and service README named only Microsoft/MAI as the voice recipient. With
  the fallback, answer text goes to ElevenLabs when MAI fails. Fixed: privacy.md (line 3 and the recipient row),
  incident-72h.md (line 3 and the recipient row), threats.md (line 3 and flow 11), `.claude/rules/copilot.md`,
  `services/copilot/README.md`. A docs fix, so no test applies.
- **Minor:** no test checked the warning that names both models (req 6). Fixed: caplog assert in
  `test_a_reading_the_main_voice_cannot_start_is_read_whole_by_the_fallback`.
- **Declined to judge, left to the owner:**
  - A reading kept in the fallback voice keeps replaying after MAI recovers, because `kept_speech` returns the
    newest reading in any voice.
  - A main voice that hangs instead of failing waits up to `copilot_voice_timeout_s` (30 s) before the fallback.

## R2 (scoped): ship

Both findings addressed; no new breakage. Outside scope: `docs/business/07-tro-ly-copilot/README.md:14` named the
model without the fallback. Fixed with one clause.

## Owner decisions after R1 (the owner asked for both declined items to be fixed)

- A fallback reading is not kept: `keep_speech` returns early unless the voice is the main one. Test:
  `test_a_reading_is_voiced_once_kept_and_logged_for_the_listener[True]` (replay is voiced again, nothing kept,
  two outbound rows).
- The main voice must give its first chunk within `START_S` = 5 s when a fallback is behind it. Test:
  `test_a_main_voice_that_hangs_hands_the_reading_to_the_fallback_soon`.
- Both tests failed first (a fallback copy was kept; `START_S` did not exist).

## R3 (scoped): ship

Both items addressed, no new breakage. Minor: the business doc (07-NV-06) still said every finished reading is kept
and replayed free. Fixed with one sentence that also names the 5 s start limit.
Accepted, not changed:
- A MAI hang after the first sentence still waits for the 30 s client timeout and then ends the reading.
- While MAI is down, each replay is paid and counted against the quota.

## Verification

- `docker compose exec -T api pytest -q -p no:cacheprovider services/copilot/tests`: 166 passed in 4.52s (9s wall), after the owner decisions
- Verify: ruff check passed, format check passed (786 files), `module boundaries ok`, `ownership ok`
- Live, from the api container with the real key (the copilot container still runs the old image): MAI answered
  502, the warning logged the status and body, the reading switched to `elevenlabs/eleven-flash-v2.5/george`, first
  audio after 2.14s, 44 chunks, about 100 KB of clean MP3 (`fffb`).
