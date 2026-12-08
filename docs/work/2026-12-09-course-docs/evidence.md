# Evidence: lệnh tái lập

## Baseline Web và Expo (2026-12-09, xem `baseline-web-expo.md`)

NX, chạy ở `wattprint-nextjs`:

```
pnpm check --force
diff -rq --strip-trailing-cr -x impeccable .agents/skills .claude/skills
cmp apps/dashboard/i18n/routing.ts apps/web/i18n/routing.ts
pnpm -r test
pnpm --filter dashboard test:coverage
```

Kỳ vọng: `Tasks: 17 successful, 17 total`, `diff` và `cmp` không in gì. Coverage ghi ra `apps/dashboard/coverage/coverage-summary.json` (file bị gitignore).

EX, chạy ở `wattprint-expo`:

```
pnpm exec eslint . --max-warnings 0
pnpm exec tsc --noEmit
pnpm exec jest --ci
```
