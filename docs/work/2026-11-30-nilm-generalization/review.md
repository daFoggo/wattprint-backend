# Independent review

Base snapshot 9635e66c35243f0fe6af8aa3ceee1fa1d3b9d989. Lane L review budget one full and up to two scoped rounds.

R1 snapshot d2ecd890c87303c86aea36d0bce9d0ca6f9df219 requested seven fixes. The duplicate-label regression reproduced two positive candidates from one reference event before the fix.

| Finding | Resolution |
|---|---|
| One plug interval could label two aggregate candidates. | Source matching requires mutual uniqueness. Ambiguous candidates remain Unknown. |
| Missing predictions could exclude a household from the quality gate. | Separate raw, measured reference and joint coverage. Missing predictions below 95% now fail a separately eligible household. |
| Windows cut short could disappear from apparent training coverage. | Report complete windows and actual class counts per source. H13 contributes zero rows. |
| NumPy bounded grouping imported optional sklearn. | Declare the dependency only on the DBSCAN path. |
| Missing planned same-mask comparison and history isolation. | Score House 2 on H8/H19/H21 using the identical coverage mask. The Plegma promotion gate excludes H3/H4/H11. |
| Heating phases described as separate household programs. | Count and report threshold-ON intervals. |
| End-to-end balance lacked a direct regression. | Test overlapping loads, warm-up and missing rows against raw watts. |

R2 snapshot a9b30bf verified all seven changes and passed all eight revised tests. Verdict ship for offline research. The R2 minor spec wording correction documents legacy homes and the precise ON-interval definition. No deferred review findings.

Local verification used the repository's locked CPython 3.14 environment. The default SDLC hook picked CPython 3.15 and could not build PyYAML without MSVC. Equivalent Ruff, formatting, module boundaries and focused tests passed using the locked runtime.
Final verification: 30 isolated NILM tests passed, default full Docker suite 893 passed / 4 skipped / 20 deselected, then final targeted Docker tests 27 passed / 3 skipped in the API image without sklearn. The external holdout and same-mask REFIT comparator both exited zero. Checked that every comparator row uses the same number of bins for both methods.
