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

Chạy từ `wattprint-fastapi` trên Windows (PowerShell; `.sh` gọi qua `C:\Program Files\Git\bin\bash.exe`). Stack `btl-wattprint` đang chạy.

## Baseline backend (`baseline-fa.md`)

```powershell
# 1. verify
uv run ruff check services libs tests
uv run ruff format --check services libs tests
uv run python services/core/scripts/check_boundaries.py
uv run python services/core/scripts/check_ownership.py

# 2. đếm test
docker compose exec -T api pytest --collect-only -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py | tail -3

# 3. predict LightGBM (script tạm, không commit; dựng Bundle bằng active_bundle + feature_frame/device_frame, bọc perf_counter quanh predict, 20 lần)
Get-Content bench_predict.py | docker compose exec -T api python -

# 4. lỗi SOA
& "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_m7.sh energy
& "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_m7.sh text2sql
docker ps --format '{{.Names}} {{.Status}}'   # kiểm container healthy sau mỗi lần

# 5. newman (cổng 21093, trong docs/course/soa/api/postman)
$env:S = (docker exec btl-wattprint-account printenv WATTPRINT_WEB_CLIENT_SECRET).Trim()
foreach ($s in 'account','energy','copilot','notification') {
  npx --yes newman run $s.postman_collection.json -e local.postman_environment.json --env-var demoSecret=$env:S --color off
}
```