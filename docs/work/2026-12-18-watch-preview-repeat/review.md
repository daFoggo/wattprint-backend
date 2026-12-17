# Review: create_watch preview `repeat`

Base: 6927164. Commit: aad0fb8. Snapshot: package `sdlc-review-6927164-0dce5e2`.

R1 (Opus, full): verdict ship, must 0, should 0, minor 1.

- Minor 1, the copilot test only asserted `True`, so a hard-coded `True` would have passed. Fixed by adding `test_a_one_off_watch_s_card_says_it_does_not_repeat`. With `"repeat": True` hard-coded, the new test fails; with the real code it passes.

Tests: test_watches, test_watch_repeat, test_copilot_actions and tests/contract gave 181 passed, 15 skipped. The one failure was `test_schema_snapshot_is_current`, which cannot pass in the container because docs/ is not mounted there. I checked the snapshot by hand: running the generator twice gave the same file (cmp).
