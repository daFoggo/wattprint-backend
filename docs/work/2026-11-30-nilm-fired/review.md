# Review

Scope is the standalone FIRED comparison. Pre-change snapshot ef62d4d9e65fd384c20daae88b37b3e86e85565a.

- R1 3b49a37 checked time splits, common masks, causality and energy units. It requested a minimum day coverage and undefined energy F1 for empty series.
- R2 98588dc confirmed both corrections for raw input and found that cached input bypassed the coverage check.
- R3 6ebc39d verified the shared guard, data shape checks and tests for the exact threshold. Final scores were withheld through all reviews.

The paired mask excludes zero or nonfinite apparent power samples and retains only full target and feature bins. A real zero apparent power can be filtered, so scores describe the retained bins. All arms use the same bins. The date split evaluates later periods in one apartment. It cannot measure generalization to a new household.

Ruff, formatting, module boundaries and 35 focused NILM tests passed in the locked CPython 3.14 environment. The automatic hook tried CPython 3.15 and failed building PyYAML because the host lacked an MSVC build toolchain. The full Docker suite was outside this offline script verification.
