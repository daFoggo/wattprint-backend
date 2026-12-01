# Review

Budget: R1 opus (lane L), fixes in one pass, no R2 (all findings were Must/Should with mechanical fixes verified by the checks below).

R1 verdict: fix 1–8; Minor 9–13. All fixed (see the agent report summarised here):

| # | Finding | Fix |
|---|---|---|
| 1 | tb_home_member.detail documented as daily/hourly | full or daily (model_home_member.py:20,33), 3 docs plus slides |
| 2 | "OpenAPI not committed" false after commit | gap reworded to the real one (no business 4xx in the contract) |
| 3 | pytest count stale | recounted 2026-12-02: 1073 collected, 1070 passed, 4 skipped |
| 4 | audit harness pointed to a deleted ledger | database/audit.md has the run commands; deleted.md S2 corrected |
| 5 | hard links let a retrain overwrite frozen weights | train_house.py writes a temp file and os.replace; selfcheck in the nilm container |
| 6 | stale diagrams | four files deleted, logged |
| 7 | mermaid in envoy-gateway-design.md | replaced by numbered steps (envoy-gateway.svg already shows it) |
| 8 | wrong alt text for the workers figure | figure and alt text corrected |
| 9–13 | backticks, REVIEW.md path, moved.md rows, Word lock files, writer count in a figure | fixed |

Checks run on the final tree: check_links (links and paths) 0 failing; ruff check and format --check clean; check_boundaries ok; full backend suite 1070 passed, 4 skipped, 20 deselected; wattprint-nextjs verify ok; wattprint-expo docs-links 73 passed; wattprint-agent check_conventions ok; SOA PDF 80 pages and slides 10 pages rebuilt and viewed.

Not done: figure labels in the SOA PDF are 5–8 pt (db-write-read-path 5.1 pt); the SOA report and slides still hold [Điền: ...] fields; OpenWeather, Telegram, SMTP and replay/insight/nilm outage scenarios were not measured.
