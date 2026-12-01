# Review

Pre-change snapshot 1dbe961968ebab40bdd693962788caa4288dded4. R1 70dbcbe identified the need to validate the combined per-label gate after balancing, prevent cross-date gaps in ECO, freeze the ECO metadata and use the full 42-day REFIT denominator. R2 44f2471 checked those fixes and the common feature support. Both reviews preceded the external scoring run. The finalized code is recorded in frozen-code-sha256.txt.

Ruff, format and boundary verification passed. The isolated focused NILM suite passed 37 tests. The default hook attempted a CPython 3.15 PyYAML source build without MSVC. Verification ran in the existing locked CPython 3.14 environment. The production API and Docker suite were outside this offline experiment.
