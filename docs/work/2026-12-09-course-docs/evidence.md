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
## Coverage Web sau WEB-1b (2026-12-09)

Chạy ở `wattprint-nextjs`:

```
pnpm --filter dashboard test:coverage
pnpm check
```

Đầu ra thật (coverage, ngưỡng `coverage.thresholds.lines = 60` đặt trong `apps/dashboard/vitest.config.ts`):

```
Test Files  70 passed (70)
     Tests  351 passed (351)
Statements   : 88.64% ( 648/731 )
Branches     : 81.7% ( 317/388 )
Functions    : 88.76% ( 158/178 )
Lines        : 90.47% ( 589/651 )
```

`pnpm check`: `Tasks: 17 successful, 17 total`, exit 0.

| Chỉ số | Trước (baseline) | Sau |
| :--- | ---: | ---: |
| File test dashboard | 57 | 70 |
| Test dashboard | 302 | 351 (+49) |
| Lines | 73,73% (480/651) | 90,47% (589/651) |
| Statements | 71,54% | 88,64% |
| Branches | 60,82% | 81,70% |
| Functions | 69,10% | 88,76% |

Phạm vi coverage giữ nguyên 34 file; chỉ đổi `lib/**` thành `lib/**/*.{ts,tsx}` để v8 không cố phân tích `lib/README.md`. Còn dưới 60%: `features/copilot/actions.ts` (54,54%, thuộc WEB-2), `lib/auth.ts` và `lib/zod-config.ts` (0%, một dòng).

## BE-2.8: kiểm chéo thêm `code` cho 404 và 422 (2026-12-09)

Đổi: `libs/wattprint_common/wattprint_common/exceptions.py` thêm hai handler. 404 (`HTTPException` hoặc đường dẫn lạ) trả `{"detail": <như cũ>, "code": "not_found"}`; 422 trả `{"detail": [<mảng lỗi như cũ>], "code": "validation_error"}`; mọi status khác giữ handler mặc định. text2sql giữ handler 422 riêng (đăng ký sau, ghi đè). `ValidationBody` thêm trường `code`.

| Nơi kiểm | Lệnh | Kết quả |
|---|---|---|
| Web `apps/dashboard/lib/http.ts:79-90` | đọc | chỉ lấy `body.detail` khi là chuỗi; 422 (mảng) vốn đã rơi về `Request failed with status 422`; thêm `code` không đổi hành vi |
| Web `apps/dashboard/lib/errors.ts:21-38` | đọc | `ruleOf` đọc `body.rule`; `isNoHome` so `code === "home_not_found"`; mã mới `not_found` không trùng |
| Expo `src/lib/errors.ts:1-71` | đọc | `detailMessage` nhận chuỗi hoặc mảng `{msg}`: `detail` còn là mảng nên vẫn chạy; `errorCode` trả `validation_error`/`not_found` cho 422/404 |
| Expo nơi dùng `errorCode` | `Grep errorCode` ở `wattprint-expo/src` | chỉ so với mã cụ thể (`home_not_found`, `last_owner`, `home_read_only`) hoặc tra bảng `KEYS[...]` rồi bỏ qua nếu không có: mã mới không đổi nhánh nào |
| Postman | `Grep 422\|404` ở `docs/course/soa/api/postman` | các ca 404/422 kiểm `status`; ca có `code` chỉ kiểm mã nghiệp vụ (`conversation_not_found`, `audio_empty`, ...), không ca nào kiểm thân 404/422 mặc định: không vỡ |
| OpenAPI | `tests/contract/test_openapi_errors.py:38` chấp nhận `HTTPValidationError` hoặc `ValidationBody` | không vỡ; `ValidationBody` giờ có `code`; `docs/course/soa/api/openapi-*.json` cần xuất lại (BE-3) |

Không đổi repo khác. Không có chỗ vỡ.

## BE-2.7: predict ngoài vòng lặp sự kiện

p50 đo được 51-547 ms (xem `baseline-fa.md` mục 3), nên bọc `asyncio.to_thread` ở `refresh.py:154`, `plans.py:281`, `plans.py:304`, `device.py:239`. `device.py:76` (`holdout`) giữ nguyên: chỉ gọi qua `asyncio.to_thread(holdout, ...)` ở `device.py:221`. `device.py:417` đã có `to_thread`. Test: `services/core/tests/test_predict_off_loop.py` (một coroutine đếm nhịp chạy trong lúc `measure_days` gọi `predict` chậm 0,2 s: trước sửa 0 nhịp, sau sửa ≥10).
## WEB-2: Zustand cho Wappi, thí nghiệm rò state SSR

Store là factory `createCopilotStore()` (`features/copilot/store.ts`), không có store cấp module; provider tạo một store mỗi lần mount bằng `useState`. Test `two stores for two users do not share state` tạo hai store cho hai người dùng, ghi vào một, kiểm store kia vẫn rỗng. Test `adoptUser` kiểm đổi user id thì store rỗng lại; test provider kiểm cùng việc qua `CopilotUser`.

Lệnh tái lập (từ `wattprint-nextjs/apps/dashboard`):

    pnpm exec vitest run features/copilot/__tests__/store.test.ts features/copilot/__tests__/copilot-provider.test.tsx features/copilot/__tests__/copilot-thread.interaction.test.tsx

Kết quả ngày 2026-12-09: 7 test store, 2 test provider, 4 test tương tác panel/thread, đều qua. Toàn bộ dashboard: 75 file, 375 test qua; lines 90,77% (610/672), ngưỡng 60%. `pnpm check`: 17/17 task thành công.

## WEB-2: phân quyền

`packages/auth/src/permissions.ts` giữ ma trận `HOME_PERMISSIONS: Record<MemberKind, ...>` (owner, member-full, member-daily, viewer). Test theo bảng giá trị: `packages/auth/src/__tests__/permissions.test.ts` (chạy `pnpm --filter @workspace/auth test`). Chặn route `/dashboard/settings/members`: `forbidden()` ở trang; kiểm lại ở `getMembersToManage` (test `features/privacy/__tests__/queries.test.ts`, vai trò member, viewer và không có nhà đều bị từ chối); `requirePermission` từ chối quyền lạ (`lib/__tests__/dal.test.ts`).

## BE-3: OpenAPI

Tái lập (từ `wattprint-fastapi`):

    uv run python services/core/scripts/export_openapi.py
    uv run --group text2sql python services/core/scripts/export_openapi.py text2sql   # rồi: uv sync
    docker compose exec -T api pytest -q services/core/tests/test_insight_api.py tests/contract/test_openapi_contract.py tests/contract/test_openapi_errors.py
    uv run --group text2sql pytest services/text2sql/tests/test_openapi_contract.py

Kết quả 2026-12-09: 5 tệp openapi-*.json xuất lại (text2sql 64 op). Test tệp khớp bản xuất chạy được khi có `docs/` (CI); trong image api bị skip, đã chạy bằng cách chép `docs/course/soa/api` vào container tạm: 18 passed. text2sql: 380 passed, 18 skipped. Account, notification, copilot, contract, test_insight_api: 409 passed, 4 skipped.

## BE-4: seed mô phỏng và demo DLQ

Dữ liệu **mô phỏng**, mỗi service ghi vào database của mình (`check_ownership.py`: `ownership ok`). Không có thiết bị giả.

Lệnh tái lập (từ gốc repo):

    docker compose exec -T api sh -c 'cd services/core && python -m scripts.seed_alerts_demo'            # --home <uuid>, --count, --purge
    docker compose cp services/copilot/scripts/seed_chat_demo.py copilot:/code/services/copilot/scripts/
    docker compose exec -T copilot python -m scripts.seed_chat_demo --home <uuid> --user <uuid>          # --purge
    docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'                     # --cleanup
    docker compose exec -T api pytest -q services/core/tests/test_seed_alerts_demo.py services/core/tests/test_demo_dlq.py services/copilot/tests/test_seed_chat_demo.py

Chạy hai lần trên stack dev, nhà "REFIT House 5" (2026-12-09):

    seed_alerts_demo (purge rồi seed lại, mọi hàng `resolved`; lần 1): added 240; 240 simulated alert(s) in 01a2400a-19d4-70a8-b5ae-0ecb8124ab41
    seed_alerts_demo (lần 2): added 0; 240 simulated alert(s) in 01a2400a-19d4-70a8-b5ae-0ecb8124ab41
    seed_chat_demo (lần 1): added 240 message(s); 240 simulated message(s) for home 01a2400a-..., user 01a2400a-1a99-...
    seed_chat_demo (lần 2): added 0 message(s); 240 simulated message(s) for home 01a2400a-..., user 01a2400a-1a99-...

Demo DLQ (thông điệp hỏng, không phải JSON, publish qua exchange `events` với khóa riêng của demo `demo.dlq`, khóa này được gắn vào hàng đợi thật `core.energy.member` trong lúc chạy; 5 lần giao lại sau lần đầu, `events.py` DELIVERY_LIMIT):

    1. before: core.energy.member=0 core.energy.member.dlq=0
    2. published demo-dlq-9d02c671 to the events exchange, key demo.dlq
    3. delivery 6 of 6: the consumer failed it
    4. dead-lettered after 6 delivery(ies): core.energy.member.dlq=1
    5. replay_dlq moved 1 message(s) back to the events exchange, key demo.dlq
       core.energy.member delivered it 6 more time(s): the consumer fails it again, so it returns to core.energy.member.dlq after 6 deliveries
       run --cleanup to remove it and the demo binding
    --cleanup: {"removed": 1}

Lưu ý: `x-death` giữ khóa `demo.dlq`, nên thông điệp phát lại đi đúng vào hàng đợi và consumer lại thất bại (số lần giao tăng lại); nó không biến mất. `--cleanup` gỡ binding `demo.dlq` (còn lại `account.member.changed`, `account.member.removed`) và xóa tin demo. Số lần giao đọc từ management API (`message_stats.deliver`).

## BE-4: bảng legacy (D3, một phần)

Đã xóa khỏi DB energy: `public.tb_user_preference`, `public.tb_notification_log` (revision `a8d3f6b1c4e7`, `services/core/alembic/versions/updates/`) và các bảng account, copilot cũ (revision `c5e9a2d7f1b8`, xem mục "BE-4b" bên dưới).

- Bằng chứng không code nào dùng: tìm `tb_user_preference|tb_notification_log|UserPreference|NotificationLog` trong `services libs tests` (trừ `alembic/versions`) chỉ còn hai model (đã xóa), hai test (`test_roles.py`, `test_domain_tables.py`) và bản đồ sở hữu trong `check_ownership.py`.
- Sao lưu: `docker exec btl-wattprint-db pg_dump -U postgres -d wattprint -t public.tb_user_preference -t public.tb_notification_log --no-owner > backups/legacy-2026-12-09.sql` (3517 byte, ngoài git). Cả hai bảng có 0 dòng trên DB dev; DB prod phải dump lại bằng cùng lệnh trước khi deploy. Khôi phục kiểm vào DB tạm `legacy_restore_check` (có `tb_users` giả): `psql -v ON_ERROR_STOP=1` chạy hết, hai bảng hiện ra; DB tạm đã xóa.
- Vòng upgrade/downgrade: `docker compose exec -T api pytest -q -m migrations services/core/tests/db` -> `14 passed, 277 deselected` (DB test; không chạy alembic lên DB dev). Downgrade tạo lại hai bảng rỗng đủ cột, khóa, grant.
## BE-4b: bảng account và copilot cũ (D3, nốt phần còn lại)

Revision `c5e9a2d7f1b8` (down_revision `a8d3f6b1c4e7`) xóa khỏi DB energy: `tb_users`, `tb_consent`, `tb_home_member`, `tb_home_invite`, `tb_deletion_saga`, `tb_guest_provision`, `ai.ai_speech`, `ai.ai_tool_call`, `ai.ai_message`, `ai.ai_conversation`, `tb_chunk`, `tb_document` (con trước cha, `DROP TABLE IF EXISTS`, không CASCADE). Giữ schema `ai` và bảng `ai.dim_*`, extension `vector`, hàm `immutable_unaccent`. Đã áp lên DB dev khi `api` khởi động lại (`select version_num from alembic_version` = `c5e9a2d7f1b8`, kiểm 2026-12-09). DB prod chưa áp.

- Hai test đỏ `test_metadata_sorted_tables_resolve`, `test_model_and_migration_indexes_agree`: đỏ từ trước BE-4. Core không còn model của `ai.*` từ M5 (không có trong `services/core/app` ở HEAD~4), nên metadata thiếu `ai.ai_*` và DB có thêm index của bảng account cũ (`ix_public_tb_users_email`, `ix_tb_consent_user_purpose_created`, `ux_tb_deletion_saga_open`, `ix_public_tb_home_invite_*`). Không do hai bảng BE-4 xóa. Hết đỏ khi bảng bị xóa và test bỏ phần của chúng.
- Số dòng các bảng trên DB dev (đếm `count(*)` 2026-12-09): `tb_users` 0, `tb_consent` 0, `tb_home_member` 0, `tb_home_invite` 0, `tb_deletion_saga` 0, `tb_guest_provision` 0, `ai_conversation` 0, `ai_message` 0, `ai_speech` 0, `ai_tool_call` 0, `tb_document` 0, `tb_chunk` 0. Không có dữ liệu thật bị mất. DB prod phải dump và đếm lại trước khi deploy.
- Sao lưu: `docker exec btl-wattprint-db pg_dump -U postgres -d wattprint -t public.tb_users -t public.tb_consent -t public.tb_home_member -t public.tb_home_invite -t public.tb_deletion_saga -t public.tb_guest_provision -t ai.ai_conversation -t ai.ai_message -t ai.ai_speech -t ai.ai_tool_call -t public.tb_document -t public.tb_chunk --no-owner > backups/legacy-2026-12-09-b.sql` (20325 byte, ngoài git). Khôi phục kiểm vào DB tạm `legacy_restore_check_b` (có `vector`, `unaccent`, `immutable_unaccent`, schema `ai`, `tb_home` giả): `psql -v ON_ERROR_STOP=1` chạy hết, 12 bảng hiện ra; DB tạm đã xóa.
- Test của core: fixture `_as_gateway`, `_account_answers`, `make_member` dùng ba bảng giả tối giản (`tb_users`, `tb_home_member`, `tb_consent`) do `pytest_configure` tạo trong DB test sau `alembic upgrade head` (`_ACCOUNT_STUBS`, `services/core/tests/conftest.py`). Test trên DB scratch (`tests/db`) không còn đọc bảng account hay copilot; đã bỏ test của chính các bảng đã xóa (`test_deletion_saga_table.py`, `test_guest_provision_table.py`, phần invite/member/document/chunk/ai trong `test_core.py`, `test_domain_tables.py`, `test_roles.py`).
- Kết quả: `pytest -m migrations services/core/tests/db` -> `13 passed, 261 deselected`; `pytest -m "migrations or not migrations" services/core/tests/db` (lần đầu, trước hai sửa nhỏ) -> `2 failed, 271 passed`, hai ca đỏ sửa rồi chạy lại xanh; 18 file test API bị đụng -> `145 passed`. Verify (`ruff`, `check_boundaries`, `check_ownership`) -> `All checks passed!`, `module boundaries ok`, `ownership ok`.

## BE-1a: `docker compose up` trên clone sạch (2026-12-09)

Lệnh: `git clone <repo local> clean-clone && docker compose -p btl-wattprint-clean -f docker-compose.yml -f override.yml up -d --wait` (override chỉ của thử nghiệm: bỏ `container_name`, đổi tag image và cổng để không đụng stack dev).

Trước (HEAD 31806ba, đọc từ compose, chưa chạy lại): clone sạch dừng ở `docker compose config` vì 20 biến `${VAR:?}` thiếu (không có `.env`); jar theme bị `.gitignore` nên Keycloak rơi về giao diện gốc; `dataset/CLEAN_House2.csv` và `dataset/models/` bị ignore nên seed không chạy; seed và `analytics_setup` là lệnh tay; replay, nilm không chờ dữ liệu.

Sau (HEAD f26d1ae, một lần chạy duy nhất, KHÔNG hoàn tất): `config` qua; build 22 image mất 189 s (có cache lớp từ stack dev); db, account-db, copilot-db, notification-db, keycloak-db, text2sql-db, mailpit, qdrant, text2sql, text2sql-worker lên; `rabbitmq` bị compose báo unhealthy (log RabbitMQ cho thấy server đã khởi động xong, rồi `erl_crash.dump`), compose dừng với `dependency failed to start`. Ngay sau đó Docker Desktop (VM giới hạn 8 GB, stack dev đang chạy) ngừng trả lời mọi lệnh (`500 Internal Server Error`), nên lần chạy thứ hai và các bước seed, smoke trên clone chưa chạy được. Chưa phân biệt được lỗi RabbitMQ là lỗi cấu hình hay do hết RAM của VM khi hai stack chạy cùng lúc.

Chưa đo: thời gian tới healthy (cả có cache lẫn không cache), seed trong container, `analytics-setup`. `scripts/smoke_up.sh` đã chạy thật trên stack dev: 10 kiểm tra `ok`, `smoke: PASS in 8 s`, Overview 200 trong 0,079 s.

## BE-5: breaker và Newman với `CONSENT_ENFORCED=true` (2026-12-09)

Stack `btl-wattprint` đang chạy, image build từ HEAD (`docker build -f services/core|account|notification|copilot/Dockerfile -t btl-wattprint-<tên> .`, core gắn ba tag api/insight/replay). Kết quả: `docs/course/soa/api/fault-results.md` (mục M8 và Newman).

```powershell
$env:MSYS_NO_PATHCONV='1'   # không đặt thì Git Bash đổi /tmp/... thành đường Windows và script treo
foreach ($s in 'energy','text2sql') {
  & "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_breaker.sh $s > "docs/work/2026-12-09-course-docs/fault-$s-after-raw.txt" 2>&1
}
docker compose -p btl-wattprint ps   # mọi container healthy (qdrant không có healthcheck)

docker exec btl-wattprint-account printenv CONSENT_ENFORCED   # true
cd docs/course/soa/api/postman
$env:S = (docker exec btl-wattprint-account printenv WATTPRINT_WEB_CLIENT_SECRET).Trim()
foreach ($s in 'account','energy','copilot','notification') {
  npx --yes newman run "$s.postman_collection.json" -e local.postman_environment.json --env-var demoSecret=$env:S --color off
}
```

## Kiểm bổ sung 2026-12-09 (sau R1 báo cáo SOA)

**Hook generic (đề Web, mục 2):** đề yêu cầu "ít nhất 2 custom hook có kiểu generic" (`de-bai-web.pdf`). Có `useVirtualRows<T>` (`hooks/use-virtual-rows.ts:16`) và `useDebouncedValue<T>` (`hooks/use-debounced-value.ts:6`), mỗi hook một file test. Đạt.

**Khôi phục backup DB energy (TimescaleDB), dev:** `pg_dump -Fc` DB `wattprint` ra 310.124.654 byte; `CREATE DATABASE restore_check`, `timescaledb_pre_restore()`, `pg_restore --no-owner`, `timescaledb_post_restore()` theo `docs/system/deploy.md` mục Khôi phục: 0 lỗi. So bản gốc với bản khôi phục: `tb_home` 4/4, `tb_device` 19/19, `tb_home_weather_hourly` 82.056/82.056, chunk 944/944, `alembic_version` `c5e9a2d7f1b8` cả hai. `tb_ingest_batch` 29.230 so với 29.180: `replay` còn ghi sau lúc dump. Không `pre_restore` thì `pg_restore` báo 6 lỗi (`could not find hypertable`, `ONLY option not supported on hypertable operations`): bước này bắt buộc. Chưa kiểm: DB energy ngoài compose (bản server), DB prod.

**Compose prod, chỉ render:** `docker compose --env-file <.env.prod.example + giá trị giả cho 39 biến ${VAR:?}> -f docker-compose.yml -f docker-compose.prod.yml config` thoát 0. Thiếu secret thì compose từ chối chạy (đúng thiết kế). Cổng publish: `envoy` 21093 và `keycloak` 21095, cả hai `127.0.0.1`. Chưa khởi động thật (VM Docker 8 GB không chạy nổi hai stack); sẽ chạy trên server sau khi push.

**BE-1a, clone sạch (HEAD fa60ec2), chạy xong:** dừng stack dev (`docker compose -p btl-wattprint stop`), `git clone` local, `docker compose -p btl-wattprint-clean -f docker-compose.yml -f override.yml up -d --wait` (override bỏ `container_name`, đổi cổng và tag image): thoát 0 sau 632 giây (có cache lớp image), gồm seed và `analytics-setup` (cả hai `Exited (0)`); clone có 1 home, 7 thiết bị, 3.492.937 dòng `tb_reading`. `scripts/smoke_up.sh`: 10 kiểm tra `ok`, `smoke: PASS in 4 s`, Overview 200 trong 0,059 giây. Lỗi `rabbitmq` unhealthy của lần thử trước không lặp lại khi chỉ chạy một stack: nguyên nhân là hết RAM khi hai stack chạy cùng lúc. Chưa đo: lần chạy không cache.
Hậu quả khi bật lại stack dev: 6 container (`keycloak-db`, `notification-db`, `text2sql-db`, `qdrant`, `insight`, `copilot`) mất alias DNS tên service sau lần Docker Desktop khởi động lại trước đó, nên `keycloak`, `text2sql`, `notification` restart liên tục (`UnknownHostException: keycloak-db`). Sửa bằng `docker compose -p btl-wattprint up -d --no-build --no-deps --force-recreate <6 container>` (volume giữ nguyên), rồi smoke trên stack dev `PASS in 4 s`.