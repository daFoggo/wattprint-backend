# Deleted

2026-12-02, authorized in goal.md. Evidence per row.

| # | Path | Size | Why |
|---|---|---|---|
| S1 | wattprint-fastapi/dataset/CLEAN_REFIT_081116.7z | 514265481 bytes | archive of extracted CLEAN_REFIT_081116/ (20/20 names and sizes match), 0 refs, gitignored |
| S2 | wattprint-fastapi/.superpowers/sdd/2026-11-01-database-design | 2186184 bytes | untracked, gitignored SDD ledger. Correction (R1): it was not 0 refs: `tests/audit/support.py:32` pointed to `.superpowers/sdd/.../run-audit.sh` in it. The folder was untracked, so git cannot restore it. Replaced by the "How to run" section in docs/database/audit.md (commands read from tests/audit/run.py and support.py) and the message now points there. Plan kept in docs/superpowers/plans |
| S3 | wattprint-fastapi/.superpowers/sdd/2026-11-01-restructure-bigger-applications | 240214 bytes | as S2 |
| S4 | wattprint-expo/.superpowers/sdd/2026-10-24-expo-base/finish-report.md | 2073 bytes | untracked, 0 refs; report exists in docs/superpowers/reports |
| A1 | wattprint-fastapi/docs/database-design-guide.md | sha256 f756eb1d0778863c… | merged into docs/database-design.md (T4); all links repointed (README, AGENTS, docs/README, .claude rules, sdlc.json) |

## Kept after checking (delete-list rows not executed)

| # | Path | Why kept |
|---|---|---|
| A2 | wattprint-nextjs/docs/client-state.md | still the target of the next-mono-base skill (SKILL.md, references/client-state.md) and .claude/rules/client-state.md; deleting breaks the skill graph and the skills diff in verify. Revisit when those cards are retired |
| A3 | wattprint-expo/docs/superpowers/backlog/2026-10-25-auth-session-store.md | docs/superpowers is history; README already says the note is out of date |
| A6 | wattprint-expo/claude-config-summary.md | already git-ignored (.gitignore:48), documented in README:279, named in scripts/docs-links.test.ts |

## Replaced by NTFS hard links (T10), sha256 identical before and after

| # | Path | Linked to | Note |
|---|---|---|---|
| A4 | dataset/CLEAN_House2.csv, CLEAN_House5.csv | dataset/CLEAN_REFIT_081116/CLEAN_House{2,5}.csv | 761 MB saved; sha256 5e3b8b30…, 897defba…; api container reads /data/CLEAN_House2.csv; replay keeps running |
| A5.1 | research_v1/model/v2_source_blend/weights/house2.pt: linked, sha 5297450ebb same, 10421051 bytes | dataset/models/nilm/house{2,5}/nilm_pipeline.pt | |
| A5.2 | research_v2/v2_2_source_calibrated/weights/house2.pt: linked, sha 5297450ebb same, 10421051 bytes | dataset/models/nilm/house{2,5}/nilm_pipeline.pt | |
| A5.3 | training/artifacts/nilm_pipeline.pt: linked, sha 5297450ebb same, 10421051 bytes | dataset/models/nilm/house{2,5}/nilm_pipeline.pt | |
| A5.4 | research_v1/model/v2_source_blend/weights/house5.pt: linked, sha 5e08e56c81 same, 10421755 bytes | dataset/models/nilm/house{2,5}/nilm_pipeline.pt | |
| A5.5 | research_v2/v2_2_source_calibrated/weights/house5.pt: linked, sha 5e08e56c81 same, 10421755 bytes | dataset/models/nilm/house{2,5}/nilm_pipeline.pt | |

Risk: a script that rewrites one of these files in place changes both names; one that replaces it breaks the link and the space comes back (scripts/unpack_dataset.py). `dataset/training/train_house.py` used to write `nilm_pipeline.pt` through the links with `torch.save`; since R1 it saves to a temp file and `os.replace`s it (`save_replacing`, proof: `--selfcheck`).

## Stale diagrams removed (R1)

Re-grepped the whole workspace (md, html, js, ts, README, other repos) before deleting: the only mention was a README line (updated). Recover with `git show b8e93a6:<path>` (all four are tracked there).

| # | Path | Why |
|---|---|---|
| D1 | wattprint-fastapi/docs/diagrams/er-diagram.svg | draws a `core.home` schema that does not exist; current ER is docs/diagrams/db-er-*.svg |
| D2 | wattprint-fastapi/docs/diagrams/data-flow.svg | 0 refs (the hits for "data-flow.svg" were privacy-data-flow.svg) |
| D3 | wattprint-fastapi/docs/diagrams/data-lifecycle.svg | 0 refs |
| D4 | wattprint-fastapi/docs/diagrams/generated/wattprint-data-to-decisions.png | 0 refs; folder is now empty |

## Old docs removed 2026-12-02 (user: clear old docs, do not bias the rebuild)

| Path | Size and recovery |
|---|---|
| docs/baocao-chang1 | 26M, 112 tracked files, recoverable from git at b8e93a6 |
| docs/concept_energy_copilot_note_en.pdf | 192K, 1 tracked files, recoverable from git at b8e93a6 |
| docs/PROJECT_CONTEXT.md | 12K, 1 tracked files, recoverable from git at b8e93a6 |
| docs/WattPrint Pitch Deck.md | 28K, 1 tracked files, recoverable from git at b8e93a6 |
| docs/sense_app_imgs | 5.2M, 24 tracked files, recoverable from git at b8e93a6 |
| docs/nilm-eval | 9.8M, 101 tracked files, recoverable from git at b8e93a6 |
| docs/database-current.html | 16K, 1 tracked files, recoverable from git at b8e93a6 |
| wattprint-document/ (outside the repo, not in git) | moved to wattprint-fastapi/docs/deliverables/{AI26C0062,sense-reference}; 73 files, sha256 identical before deleting the folder; the 115 MB mp4 is git-ignored (over the 100 MB GitHub limit) |

## Old SOA material and pre-sdlc plans removed (user order: rebuild SOA from the real system; keep only the Envoy part)

Kept: docs/soa/requirement-soa.docx and requirement-web.pdf (course briefs), requirement-map.md (new), envoy-gateway-design.md (the Envoy part, extracted), template/ (course Word template and style reference, from the old draft/nguon). Recoverable from git at b8e93a6.

| Path | Note |
|---|---|
| docs/soa/BaoCao-SOA-WattPrint.docx | 1 tracked files |
| docs/soa/BaoCao-SOA-WattPrint.pdf | 1 tracked files |
| docs/soa/SOA-WattPrint-Slide.pdf | 1 tracked files |
| docs/soa/SOA-WattPrint-Slide.pptx | 1 tracked files |
| docs/soa/draft | 7 tracked files |
| docs/soa/slide | 10 tracked files |
| docs/soa/TU-DIEN-THUAT-NGU.md | 1 tracked files |
| docs/soa/_scratch | 0 tracked files |
| docs/superpowers | 10 tracked files |
| docs/architecture/00-overview.excalidraw | 1 tracked files |
| docs/architecture/01-system-context.excalidraw | 1 tracked files |
| docs/architecture/02-container.excalidraw | 1 tracked files |
| docs/architecture/03-component-core.excalidraw | 1 tracked files |
| docs/architecture/04-component-nilm.excalidraw | 1 tracked files |
| docs/architecture/05-component-insight.excalidraw | 1 tracked files |
| docs/architecture/06-component-copilot.excalidraw | 1 tracked files |
| docs/architecture/07-component-text2sql.excalidraw | 1 tracked files |
| docs/architecture/gen_excalidraw.py | 1 tracked files |

Note: docs/eval/prompt-baseline.txt was removed by mistake in the same pass and restored from git (chatbot-eval.md still cites it).
