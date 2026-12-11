# Worker NX: wattprint-nextjs docs, web report and deck

Read `D:\Dev_Projects\project-wattprint\wattprint-fastapi\docs\work\2026-12-11-docs-refresh\brief-common.md` and
`facts.md` there first. Repo: `D:\Dev_Projects\project-wattprint\wattprint-nextjs`.

Scope (edit only these):
- `README.md`, `docs/*.md` (notably `authentication.md`, `handoff.md`, `debt.md` only for items now done), skill
  copies only if they state a now-wrong fact (keep `.agents/skills` and `.claude/skills` identical).
- Web course: `docs/course/web/requirement-map.md`, `notes.md`, `evidence/evidence.md`, `report/ch01..ch08.md`,
  `report/bao-cao-web-wattprint.docx`, `slides/web.py` and the built `slide-web-wattprint.pptx`.

What changed for the web: native account settings page `/dashboard/settings/account` (Hairline UI) with step-up
dialog, sessions, password, email with code, 2FA, Google link, delete; native forgot-password page; device money
uses the cycle's own kWh; app now at full parity and gets phone notifications (web keeps mail); everything in prod
(dashboard `https://wattprint-dashboard.vercel.app/`). Tests now 528 (dashboard 457, auth 38, web 22, ui 11);
commits in `facts.md`.

The Word report: the owner edited `bao-cao-web-wattprint.docx` by hand after the markdown, so the docx is the
submitted copy. Change it surgically with python-docx (`uv run --with python-docx`): replace the text of the runs
that hold a stale claim, keep styles, captions, numbering and images; never rebuild the docx from markdown. Make the
same change in the matching `chNN.md`. Delete the stale Word lock file `report/~$o-cao-web-wattprint.docx` if Word is
not running. Keep within the 20-page content cap: replace sentences, do not add sections. If a screenshot in the
report shows the old account page and a new one is needed, say so in `worker_done` instead of inventing it.

The deck: edit `docs/course/web/slides/web.py` (keep the owner's commit `055ba54` edits), rebuild with
`uv run web.py` from that folder, then `powershell -File ..\..\slides\embed-fonts.ps1 <pptx>` and
`uv run ..\..\slides\verify.py` if it applies (read `docs/course/slides/README.md`). Look at the rendered slides you
changed. Max slide count unchanged.

Checks before `worker_done`: `pnpm check` in the repo root,
`diff -rq --strip-trailing-cr -x impeccable .agents/skills .claude/skills` empty, deck rebuilt without errors.
