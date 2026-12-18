# Review: invite tests

Base: 65c91e4. R1 (sdlc:reviewer, full, opus): ship, must 0, should 0, minor 0.

After the package, test-only changes, run by hand (12 passed, 18/12/2026):
- `test_an_expired_or_wrong_code_is_refused_and_guessing_stops` asserts the nine tries before the 429 are 404.
- `test_a_wrong_code_then_the_right_one_joins` added for basis paths P3 and P7 of the appendix (a recent try that does not block; a code with no home).
No production code changed.
