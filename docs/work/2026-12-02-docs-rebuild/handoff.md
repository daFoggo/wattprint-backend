# Handoff, 2026-12-02

Read this first. Memory loads by itself: course-project-decisions, documentation-writing-standard, nilm-research-goal.

## State

| Work | State | Where |
|---|---|---|
| sdlc plugin 0.5.14 | Done: pushed 63719b9, installed for Claude, Codex, Antigravity, Copilot | D:/Dev_Projects/ai-native-sdlc |
| NILM direction | Settled; nothing running | ../2026-12-02-nilm-self-discovery/decision.md |
| Milestone commit | 8aec32d on branch chore/project-cleanup (local, not pushed) | wattprint-fastapi |
| Remove the old voice/LLM provider, suspend voice | Paused. Half-done backend edits (17 files) in `git stash` "wip: remove old provider"; web untouched. Artifacts approved (delegated) | ../2026-12-02-remove-old-provider/ |
| Audits (backend, clients, docs) | Paused, nothing written | audit/ (to create) |
| Docs rebuild | Not started; spec and plan come from the audits | this folder |

Stacks running: fastapi compose (project wattprint, API :11093 healthy) and agent compose (project ai-agent-superset-standalone, :11101).

## Next, in order

1. NILM, option B then A (the user has not chosen; ask once): read in full Castangia 2024 (IEEE TII, 10.1109/TII.2023.3334279), Pusceddu 2025 (Applied Energy, 10.1016/j.apenergy.2025.125943), Energy and Buildings 2026 (10.1016/j.enbuild.2026.117632); paywalled, the user may supply PDFs. Then E0 (download about 8 GB ENERTALK, homes 02 06 11 15 18), lane L, planner opus then implementer sonnet. H0 and H5 are never held-out.
2. Old provider removal: `git stash pop`, check what the implementer did against plan.md, finish backend, then web, then R1 opus.
3. Audits, at most 3 agents in parallel, each with `model` set: backend (sonnet), clients (sonnet), docs inventory (needs Bash: general-purpose haiku or runner, not scout).
4. Docs rebuild: spec, plan, delete list shown to the user before deleting, then rewrite. Requirement maps for SOA and Web, business-flow map for BA.

## Dataset measurements (nothing deleted)

| Candidate | Saves | Evidence |
|---|---|---|
| dataset/CLEAN_REFIT_081116.7z | 514 MB | Archive of the extracted folder (same 20 files); referenced nowhere |
| dataset/CLEAN_House2.csv, CLEAN_House5.csv | 761 MB | Same sha256 as the copies in CLEAN_REFIT_081116/; but replay_refit.py, seed_demo_homes.py, eval_nilm.py and the api mount (REFIT_SEED_DIR=/data) read the root copies: change the paths first |
| .pt copies in research_v1, research_v2, training/artifacts | about 50 MB | Same sha256 as models/nilm/house2 and house5; gitignored |

wattprint-document: _archive 123 MB (Sense recording and frames), AI26C0062 2.7 MB (final slides, Wappi assets).
