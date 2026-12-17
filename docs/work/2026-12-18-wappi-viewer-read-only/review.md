# Review: Wappi viewer read-only

Base: 7780d96. Commit: 53cec79. Package: `sdlc-review-7780d96-481f332`.

R1 (Opus, full): verdict ship, must 0, should 0, minor 0. One item was declined to judge: when the model calls no tool, a viewer's reply has no links. The spec's Decision chose this, and the live check shows the explanation is still there.

Tests: the copilot suite gave 229 passed. Both new or changed viewer tests failed first: the refusal said "unknown tool", and the system prompt had no read-only line.
