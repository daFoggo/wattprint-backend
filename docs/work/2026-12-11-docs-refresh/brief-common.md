# Docs refresh: shared brief (read first)

Goal: every project doc, the course reports and the web slide deck describe the system as it is now, assuming
everything is in production. Facts and numbers: `D:\Dev_Projects\project-wattprint\wattprint-fastapi\docs\work\2026-12-11-docs-refresh\facts.md`
(copy numbers from there; anything else, check in the code before writing it).

Process (from `D:\Dev_Projects\project-wattprint\CLAUDE.md`):
- This is lane S documentation work (no code logic). Do not change application code, tests or config.
- Read the repo's `AGENTS.md`/`CLAUDE.md` and `docs/writing-standard.md` before editing. Vietnamese course docs keep
  Vietnamese; team voice ("nhóm"), confident, limits only in the limits section, no author notes, no internal
  decision ids, no "đã kiểm ngày ...".
- Find stale text with searches, not by memory: `mock`, `giả lập`, `chưa nối`, `D25`, `cắt`, `Keycloak account console`,
  `trang tài khoản của Keycloak`, `chưa triển khai`, `chưa deploy`, `local`, `ptitai`, old counts (`61`, `18/30/9/4`,
  `480`, `1360`, `1281`, `783`, `790`, `174`, `404`, `212`), `email` next to alerts/weekly summary, `FCM`, `push`.
- Replace stale text in place; do not append "update" sections. Delete what is no longer true. Never restore a doc
  someone deleted. Keep the length about the same (the web report has a hard 20-page content cap).
- Diagrams that now show wrong facts: fix them with the `diagram-design` skill's own tooling if the source exists
  (html/svg), re-export the png, and look at the png before committing. Do not redraw diagrams that are still right.
- Secrets never go in docs. Never name `ptitai.org`.
- Commit locally in your repo when done, grouped by topic, Conventional Commits (`docs(<scope>): ...`), no
  `Co-Authored-By` or any attribution line. Never push. Commit hooks must pass; do not bypass them.
- Only edit files in your repo. Another worker edits each other repo at the same time.

Deliverable in `worker_done`: the files changed per commit (commit ids), each stale claim you fixed (one line each),
claims you could not verify, and the output of the repo's check commands named in your task.
