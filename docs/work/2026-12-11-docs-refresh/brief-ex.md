# Worker EX: wattprint-expo docs

Read `D:\Dev_Projects\project-wattprint\wattprint-fastapi\docs\work\2026-12-11-docs-refresh\brief-common.md` and
`facts.md` there first. Repo: `D:\Dev_Projects\project-wattprint\wattprint-expo`.

Scope (edit only these): `README.md`, `docs/course/README.md`, `docs/*.md` (architecture, data-fetching,
client-state, design-system, performance, components), `.claude/skills/wattprint-base/**` where it states a now-wrong
fact, `docs/debt.md` items that are now done, `docs/superpowers/HANDOFF.md` if it states the app's scope.
Do not edit `docs/work/**` history or `src/**`.

What changed: the app has full parity with the web on the real API (Now, Money, Devices, Stats, Alerts with
watches and feedback, savings plans, today overview, Wappi text over SSE and voice, phone notifications through FCM
with an in-app list, native account settings with step-up, forgot password, `PreviewState` sample previews). No
mock domains remain: verify by searching `src/` for mock data imports outside tests before you write that. It runs
against prod (`api-wattprint.ript.vn`, `auth-wattprint.ript.vn`). Tests 1363 in 160 suites.

`docs/course/README.md` lists 7 real and 5 mock domains: rewrite that list from the code (feature folders in
`src/features`, their `api.ts`), keep the demo account section and the run steps accurate.

Checks before `worker_done`: `pnpm format:check && pnpm check` (includes `scripts/docs-links.test.ts`).
