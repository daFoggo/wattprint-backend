# Status: docs refresh (2026-12-11)

Owner asked: update every project doc, slide and report to the latest state, assuming everything is in prod.
Lane S (docs only), one fact-check review at the end by the coordinator.

| Worker | Dispatch | Scope |
| --- | --- | --- |
| FA | `ctx_d21c7466eac7` (codex gpt-6.2-sol) | backend docs, SOA report |
| NX | `ctx_331a2e72d3d4` | web docs, web report md + docx, web deck |
| EX | `ctx_42b414abc165` | app docs, `docs/course/README.md` |

agy (gemini-4-neon) ran out of quota at once (resets about 17:00); its three workers were stopped with no edits and
restarted on codex.

Run `run_823e90aecd22`. Next: check each worker's commits against `facts.md`, then report.

## Result (2026-12-11)

| Repo | Commits | Checks |
| --- | --- | --- |
| FA | `63d390c`, `45a92b3`, `475b27c`, `d5c3673` (52 files, 13 figures redrawn) | verify ok; 503 links and 856 path refs resolve |
| NX | `8824a97`, `7229e5f` (docx rebuilt by `build_docx.py`, 19 content pages), `8787d95` (deck, 39 slides) | `pnpm check` 17/17, 528 tests |
| EX | `26b10ab` | `pnpm check` 1363 tests, docs links 139, expo-doctor 20/20 |

Coordinator checked: ch03 architecture figure (Admin API edge, FCM box), web report cover and chapter 2, deck slides 5-8.
Not re-measured: Lighthouse numbers and screenshots stay labelled as the earlier measurement.
