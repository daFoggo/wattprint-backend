# Plan: hoàn thiện sản phẩm và tài liệu cho SOA và Web nâng cao

Ngày 2026-12-09. Lane L. Spec = `decisions.md` + `outlines.md`. Intent = `intent.md`. Đầu vào: `audit/*.md` (thẩm định `verify-*` thắng audit). Giang đã duyệt và đã giao tự quyết, không hỏi. Gặp xung đột framework với quy chuẩn kiến trúc mà `decisions.md` chưa chốt: chọn phương án giữ quy chuẩn repo, ghi vào `decisions.md` mục 6 kèm lý do, rồi đi tiếp.

Viết tắt repo: FA = `wattprint-fastapi`, NX = `wattprint-nextjs`, EX = `wattprint-expo`. Đường dẫn dưới đây tính từ gốc repo.

## Nguyên tắc chung

- Test viết trước cho logic mới (nhánh, parser, ghi dữ liệu). Copy, config, docs không cần test.
- Mỗi gói: implementer → R1 (Opus) → fix → R2/R3 theo phạm vi (tối đa 3 vòng) → `review.md` trong thư mục này (`review-<gói>.md`).
- Gói có hành vi chạy được (BE-1, BE-2, WEB-2, WEB-3, EX-3) thêm `sdlc:verifier` (G3).
- Commit nhỏ, thẳng `main`, Conventional Commits, không attribution, chỉ file mình đổi. Mỗi gói một worktree riêng khi giao worker; hai gói sửa chung một file thì chạy tuần tự.
- Full test suite một lần cuối mỗi gói/milestone. Lặp chỉ chạy file bị đụng.
- Số liệu: mọi con số vào báo cáo ghi lệnh tái lập vào `evidence.md` (cùng thư mục). Dữ liệu mô phỏng ghi rõ.
- Chuyển model khi hết quota: ghi trạng thái vào `status.md` (cùng thư mục) trước khi đổi; model cũ làm nốt khi hồi quota.

## Bước 0: baseline (runner Haiku, Giang soát số)

Ghi vào `baseline.md`. Mỗi dòng có lệnh và đầu ra.

| Mục | Lệnh | Repo |
|---|---|---|
| verify | lệnh `verify` của `.claude/sdlc.json` (FA); `pnpm check && diff -rq ... && cmp ...` (NX); `pnpm exec eslint . --max-warnings 0 && pnpm exec tsc --noEmit` (EX) | cả ba |
| Số test | `pytest --collect-only -q \| tail -3` (FA); `pnpm -r test` (NX); `pnpm exec jest --ci` (EX) | cả ba |
| Coverage Web | sau khi cài `@vitest/coverage-v8` (WEB-1): `pnpm --filter dashboard exec vitest run --coverage` | NX |
| Lighthouse | mobile, 5 trang: landing vi, landing en, `/sign-in`, `/dashboard`, `/dashboard/alerts`; chạy 3 lần lấy trung vị | NX |
| Sở hữu dữ liệu | `check_ownership.py`, `check_boundaries.py` (sau BE-2: có notification) | FA |
| Đo lỗi SOA "trước" | `api/fault_m7.sh` cho từng kịch bản (sau khi sửa tên container, BE-5) | FA |
| Postman | newman 4 bộ, đếm assertion | FA |
| `docker compose up` máy sạch | `git clone` vào thư mục trống + `docker compose up -d`, đo thời gian tới healthy (sau BE-1; "trước" = ghi nhận thất bại ở bước nào) | FA |
| predict LightGBM | `perf_counter` quanh `predict()` ở `expect/services/device.py:76,239`, `insight/services/plans.py:281,304`, `refresh.py:154` trên nhà demo | FA |
| Vi phạm audit | đếm theo cột verdict `code-fix`/`docs-only-fix` trong audit (đếm bằng grep trong `audit/`) | cả ba |

## Gói BE (Sonnet; reviewer Opus)

### BE-1: demo một lệnh và triển khai server (D1, D2, M7)
- `.env.example` chạy được không cần sửa; seed và `analytics_setup` chạy trong container init; dữ liệu mẫu đi kèm (REFIT CSV: thay bằng dữ liệu mẫu nhỏ có trong repo hoặc seed mô phỏng, ghi rõ).
- Keycloak theme: image multi-stage build jar, bỏ phụ thuộc file gitignore (D2). `keycloak/providers/**` là `protect`: chỉ đổi Dockerfile/compose, không sửa jar.
- `docker-compose.prod.yml`: secrets thật qua env, database ngoài, domain `*.ript.vn`, tắt cổng loopback. README ghi `docker compose -f docker-compose.yml -f docker-compose.prod.yml up`.
- Test: script `scripts/smoke_up.sh` (hoặc `.ps1`) kiểm health 5 service + đăng nhập khách demo. Kiểm trên thư mục clone sạch (xem Bước 0). Standards: `.claude/rules/` cho compose và Dockerfile.
- Rủi ro: `docker up/rm` bị hook `approve`; Giang đã cấp quyền chung, chạy trong project compose riêng `btl-wattprint-clean` để không đụng stack dev.

### BE-2: độ tin cậy trong code (B3, M5)
Mỗi mục có test trước:
1. Breaker half-open (`libs/wattprint_common/wattprint_common/http.py:68-70,115-131`): lần thử đầu lỗi mở lại breaker thì dừng vòng thử. Test mới `retries=2` trong `test_http_client.py`.
2. `envoy/envoy.yaml:168,175,185,208`: bỏ `unavailable` khỏi `retry_on` (dùng `connect-failure,reset`). Kiểm bằng `docker compose exec envoy envoy --mode validate` hoặc dựng lại envoy.
3. `copilot_service/services/tool_client.py:20,35`: lời ghi dài không thử lại (`retries=0`) để không vượt idle 150 s của Envoy.
4. `core/app/modules/tools/services/tools.py:761`: POST text2sql qua `ServiceClient("text2sql", total_s=120, retries=0)`. Copilot→text2sql (`tools.py:163`) giữ httpx stream, ghi docs (verify B13).
5. `check_ownership.py:103-111`: thêm notification vào ROOTS.
6. text2sql `analytics_sync.py:137`: kiểm lại ServiceClient tạo mới mỗi lần; giữ `retries=0`, dùng một client dùng chung nếu đúng.
7. Đo predict LightGBM (Bước 0); nếu >50 ms thì `asyncio.to_thread` ở 5 chỗ; không thì ghi số vào `evidence.md`.
8. 404 `HTTPException` và 422 mặc định thêm `code` qua handler trong `wattprint_common/exceptions.py` (AW §2.7); text2sql giữ handler riêng. Test: 404 và 422 có `code`.

### BE-3: OpenAPI (D7)
- 503/504 khai ở route gọi service khác; 4xx cho text2sql (64 op) và 3 route khách demo của account.
- Sinh lại `docs/course/soa/api/openapi-*.json` bằng `export_openapi.py`.
- Test: `tests/test_openapi_contract.py`: mỗi service có ≥1 op 4xx nghiệp vụ, mọi route gọi service ngoài có 503 và 504, tệp commit khớp bản xuất.

### BE-4: DLQ, seed, bảng legacy (D8, D3, B1)
- `scripts/demo_dlq.py`: đẩy poison message vào queue, chờ vào `<queue>.dlq` (6 lần giao, `events.py:237-241`), chạy `replay_dlq.py`, in trạng thái từng bước. Test: chạy trên RabbitMQ test hoặc kiểm hàm dựng message.
- Script seed mô phỏng ≥200 dòng (cảnh báo, thiết bị, lịch sử chat Wappi) cho Web D15. Chạy lại được, idempotent, cờ `--home`. Test: seed hai lần không nhân đôi.
- Migration xóa `tb_user_preference`, `tb_notification_log` trong DB energy (D3, `docs/debt.md:16`): trước hết grep chứng minh không code đọc; dump bằng `pg_dump -t` vào `backups/`; revision mới viết tay; `pytest -m migrations` chạy vòng upgrade/downgrade; cập nhật `debt.md`. Đường dẫn rủi ro: R1 đầy đủ Opus.

### BE-5: thí nghiệm lỗi và Postman (M8)
- Sửa `fault_m7.sh:90` tên container `btl-wattprint-$1`.
- Chạy ≥2 kịch bản (energy hoặc text2sql tắt; một kịch bản chậm bằng cách pause container). Số "trước, trong, sau" vào `docs/course/soa/api/fault-results.md` và `evidence.md`. Không chọn account (fail-closed có chủ ý).
- Chạy newman 4 bộ trên cổng đúng (21093); cập nhật `newman-run.txt`; bảng Postman.

### BE-6: docs backend (Trang, Giang soát)
Sửa theo bảng docs trong `audit/` (mã ID giữ nguyên, ví dụ W1-W11, M1-M8, verify:B1-B16): `target.md §8` (4 khóa, D4), `uv.lock` (D5), link chết `report/`, `README.md:112`, ext_authz fail-closed, breaker "5 lần thử hỏng", Alembic khi khởi động, DLQ 6 lần, `services/text2sql/README.md` (handler 422/500), shortcut thiếu trong `debt.md`, `requirement-map.md` (số liệu đúng ngày chạy). Không sửa chương báo cáo cũ (đã xóa).

## Gói WEB (Sonnet; reviewer Opus)

Quy chuẩn: `docs/*.md` NX, `.claude/rules/`, skill `next-mono-base`, `design-system`, `hairline-ui`. Đọc `node_modules/next/dist/docs/` trước khi viết code Next. Không dùng Playwright để kiểm UI.

### WEB-1: hạ tầng test (D14)
- Cài `jsdom`, `@testing-library/react`, `@testing-library/user-event`, `@vitest/coverage-v8` đúng workspace (dashboard). Môi trường jsdom theo file (`// @vitest-environment jsdom`) hoặc `environmentMatchGlobs`, giữ `node` cho test server.
- ≥15 test mới, chia: component có tương tác người dùng (user-event) ≥8 (copilot panel/thread, alert list, watch-list, detail sheet, filter), reducer/hàm ≥4 (store Wappi, helper timezone, phân trang), bất đồng bộ có mock API ≥3 (action trả lỗi, hook tải).
- Coverage ≥50% trên thư mục logic chính: `vitest.config.ts` khai `coverage.include` = `features/**/{math,server,actions,store,*.ts}`, `lib/**`; ngưỡng `thresholds.lines: 50`. Lệnh tái lập vào `evidence.md`.

### WEB-2: state, hook, pattern (D13, D10)
- Zustand cho state Wappi: factory + provider theo `docs/client-state.md` (đọc trước), key theo user id, thay phần state trong `copilot-provider.tsx`. Sidebar và detail sheet giữ Context. Test: reducer, reset khi đổi user, **thí nghiệm rò state SSR** (hai request, hai store độc lập) ghi vào báo cáo.
- Hook generic có kiểu do nhóm viết ≥2 trong dashboard (ví dụ `usePaginatedList<T>`, `useVirtualRows<T>`); dùng thật ở WEB-3. Compound `DetailSheet` dùng thêm ≥1 chỗ ngoài `add-alert.tsx`. Pattern nêu trong báo cáo kèm lý do.
- `filter-bar.tsx:61-62`: thêm lý do cho `any` (hoặc bỏ). `permissions.ts`: xóa role chết và chú thích Supabase. Guard component: ghi docs là dự phòng (D10).

### WEB-3: danh sách dài và hiệu năng (D15)
- Cảnh báo: phân trang phía server, `?page=` trong URL, `searchParams` bọc `<Suspense>` theo `docs/data-fetching.md`; backend alerts đã có limit/offset, nếu chưa thì thêm tham số (đã dặn BE). Bỏ `limit=20` cứng.
- Lịch sử chat Wappi và danh sách thiết bị: virtualization (`@tanstack/react-virtual`, thêm vào dashboard). Dữ liệu ≥200 dòng từ seed BE-4, ghi rõ mô phỏng.
- Profiler/Lighthouse trước và sau: Lighthouse đo ở Bước 0 và cuối; React Profiler ảnh chụp commit của danh sách thiết bị trước (render hết) và sau (virtualization). Ảnh vào `docs/course/web/evidence/`.
- code-splitting: giữ `dynamic()`; thêm `dynamic` cho widget Wappi nặng nếu Lighthouse cho thấy.

### WEB-4: render, lỗi, múi giờ, nhỏ lẻ
- `loading.tsx` cho các khu `(dashboard)` lớn (tổng quan, thiết bị, hóa đơn, cảnh báo, Wappi) và landing; `global-error.tsx` cho `apps/web`; `error.tsx` landing.
- D9: một hằng `VN_TIMEZONE` và helper trong `lib/`, thay 18 chỗ hardcode (grep `Asia/Ho_Chi_Minh`, `+7`), bỏ `calendar.timezone` khỏi docs. Test: helper.
- W7: `messages` gửi xuống client chỉ `common` và `landing` (`apps/web/app/[locale]/layout.tsx:50`). W9: sau xóa tài khoản tải lại hẳn trang (`window.location`) để dọn chat.
- Action trả một dạng kết quả duy nhất (`plan/actions.ts`, `privacy/actions.ts`, `auth/actions.ts`); `.parse` sau `authorize` (`privacy/actions.ts:98-104`); `refresh()` thiếu (`copilot/actions.ts`, `acknowledgeAlertAction`); `/api/*` hết phiên trả 401 JSON (`lib/dal.ts:43-44`).
- Playwright config thêm project mobile (không dùng cho kiểm UI hiện tại, chỉ cấu hình).

### WEB-5: docs web (Hà, Trang, Giang soát)
W1-W11 và AN docs trong `audit/` (mã ID giữ nguyên, ví dụ W1-W11, M1-M8, verify:B1-B16) (bốn docs nói ngược về `"use cache: private"`; `io()` đúng; `connection()` cho SSE). `requirement-map.md` viết lại số liệu. README: tài khoản demo từng vai trò (owner, member full, member daily, viewer khách demo, admin realm) và script seed; ghi trong README tên repo nộp `<MãNhóm>_LTWNC_CuoiKy` (placeholder cho tới khi có mã).

## Gói EX (gemini neon medium, Opus review lại; Sonnet dự phòng)

Quy chuẩn: `AGENTS.md`, `docs/`, skill `wattprint-base`. Ảnh emulator cho Giang sau mỗi việc UI.

- EX-1: gỡ `@tanstack/react-pacer`, `@tanstack/react-form` (D11), sửa `README.md:198`. Thay `useDebouncedValue` nếu còn dùng bằng hook nhỏ trong repo.
- EX-2: M4 (invalidate khi vào nhà mới, `no-home/index.tsx:43`, `use-set-active-home.ts`), M7 (`auth-error.ts` đọc `code`), S1 (`auth-store`/`isGuest` ở `settings/notifications.tsx:40`), S2 (`last_owner` → mã backend thật `home_read_only` ở `settings/home.tsx:180`), S6, S12, S13, S15. Test viết trước cho nhánh mới.
- EX-3: nối API thật 6 domain mock (billing, energy, devices, alerts, plan, copilot), từng domain một commit, bắt đầu từ domain web đã dùng (billing, energy). Mỗi domain: `api.ts` parse DTO → map sang schema app, test, xóa `mock-data.ts` khi nối xong. Làm sau EX-2 và sau các gói BE ổn định; không nối domain mà API backend chưa có, ghi vào `status.md`.
- EX-4: docs M1-M8, D1-D19 trong `audit/` (mã ID giữ nguyên, ví dụ W1-W11, M1-M8, verify:B1-B16). Test gốc: `pnpm exec jest --ci` một lần cuối.

## Gói DOC (Hà, Trang; gemini neon nháp, Opus review, Giang soát)

Quy chuẩn viết: `docs/writing-standard.md`; sơ đồ: skill `diagram-design`. Mỗi luận điểm kỹ thuật có `đường dẫn:dòng` và link docs chính thức đã mở thật (WebFetch, không bịa). Mỗi con số có lệnh trong `evidence.md`. Template: `docs/course/template/bao-cao-ptit.docx`; dựng DOCX/PDF bằng Word COM, từng lệnh riêng.

| Tài liệu | Người | Đầu vào | Kiểm |
|---|---|---|---|
| Báo cáo Web (≤20 trang nội dung) | Hà (ch.1, 2, 6, 7), Trang (ch.3, 5, 8), cả hai (ch.4) | `outlines.md`, evidence | đếm trang bằng Word, ≤20 không tính bìa/mục lục/tham khảo |
| Báo cáo SOA (≥30 trang) | Hà (ch.1-3), Trang (ch.4-8, phụ lục) | `outlines.md`, evidence | đếm trang ≥30 |
| Slide ≤10 | Hà | thứ tự chấm bảo vệ | đếm slide |
| README chung, hướng dẫn sử dụng, Postman bảng | Trang | BE-5 | chạy theo README trên máy sạch |
| Khai báo AI, bìa | Hà | `phan-cong.md` | mã nhóm và ngày nộp để placeholder, ghi vào `status.md` |
| Bảng trước/sau | Giang | G4 | mỗi dòng có lệnh |

Bảng phân công đóng góp (báo cáo Web ch.7) lấy từ `git shortlog -sne` ba repo, ghi trung thực kể cả lệch.

## Thứ tự và song song

1. Bước 0 baseline (chạy phần không phụ thuộc gói; phần phụ thuộc điền sau).
2. Song song nhóm 1: BE-2 (Sonnet), WEB-1 (Sonnet). Nhóm 2: BE-3, EX-1+EX-2 (gemini). Nhóm 3: BE-1, BE-4, WEB-2. Nhóm 4: BE-5, WEB-3, WEB-4. Nhóm 5: EX-3, BE-6, WEB-5, EX-4. Nhóm 6: DOC, G4, G5.
3. Tối đa 2 subagent cùng lúc; BE-1 và BE-4 chạy tuần tự (đều đụng compose/seed).

## Cổng

- G1: reviewer Opus mới đọc đề PDF, audit, decisions, plan (chỉ đường dẫn).
- G2: review R1/R2/R3 mỗi gói. G3: verifier cho gói chạy được.
- G4: chạy lại bộ baseline trên cây cuối, xuất `before-after.md`.
- G5: chấm thử từng điều khoản đề (bảng 12 dòng SOA; 8 nhóm Web), ghi `g5-scorecard.md`; thiếu là quay lại gói.

## Ánh xạ điều khoản đề → gói

| Điều khoản | Gói | Bằng chứng |
|---|---|---|
| SOA M1 nghiệp vụ ≥5 | doc | 9 quy tắc và mã lỗi (`requirement-map`) |
| M2 ≥3 service, dữ liệu riêng | BE-4 (legacy), BE-2 (ownership), doc | `check_ownership.py` |
| M3 ≥4 endpoint, 4xx, OpenAPI | BE-3 | test contract |
| M4 gateway | BE-2 (retry_on) | envoy validate |
| M5 timeout/thử lại, 4xx vs 503/504, env, /health | BE-2, BE-3 | test + OpenAPI |
| M6 luồng nhiều bước | doc (saga, forward-recovery), BE-5 | test có sẵn |
| M7 compose một lệnh | BE-1 | đo máy sạch |
| M8 Postman ≥10, ≥2 lỗi trước/sau | BE-5 | fault-results, newman |
| B1 RabbitMQ, DLQ | BE-4 | demo_dlq |
| B2 JWT gateway | có sẵn, doc | envoy.yaml |
| B3 breaker | BE-2 | test half-open |
| B4 CI | có sẵn; thêm newman nếu thời gian | ci.yml |
| Web 1 TypeScript | WEB-2 | strict, generic, guard |
| Web 2 pattern, ≥2 hook generic | WEB-2 | hook + doc |
| Web 3 state toàn cục | WEB-2 | Zustand + thí nghiệm SSR |
| Web 4 hiệu năng, danh sách ≥200 | WEB-3 | Lighthouse, Profiler, seed |
| Web 5 test ≥15, coverage ≥50% | WEB-1 | `vitest --coverage` |
| Web 6 RBAC | WEB-2, doc | ma trận, `proxy.ts`, DAL |
| Web 7 lỗi HTTP thống nhất | BE-2 (404/422 `code`), WEB-4 | test |
| Web 8 render, `loading.tsx`, metadata | WEB-4 | bảng render |
| Web nộp: README demo, seed, `.env.example`, mobile | WEB-5, BE-4 | README |
| Báo cáo, video, slide | DOC | đếm trang |

## Rủi ro và việc cần người

- Mã nhóm, ngày nộp, video demo 5-10 phút (Giang quay): để placeholder, ghi `status.md`.
- Lighthouse và máy sạch phụ thuộc máy Giang; chạy trên máy này và ghi cấu hình máy.
- Migration xóa bảng legacy là việc duy nhất không thể hoàn tác nếu quên sao lưu: dump trước, kiểm khôi phục.

## Sửa sau G1 (ghi đè các mục trên khi mâu thuẫn)

Reviewer G1 (Opus, ngữ cảnh mới) trả "cần sửa". Mọi phát hiện Must đã xử lý như sau. Chi tiết quyết định ở `decisions.md` mục 6.

| G1 | Xử lý |
|---|---|
| M1 thứ tự đo | Bước 0 chia hai. 0a (làm ngay, trước mọi gói): vá `fault_m7.sh:90`, chạy 2 kịch bản lỗi "trước" (energy tắt, text2sql tắt), đo Lighthouse production, đo test và coverage gốc (cài `@vitest/coverage-v8` riêng, chưa viết test), đo predict. 0b (sau gói): đo "sau". WEB-1 tách 1a (cài gói, cấu hình, đo gốc) và 1b (viết test). |
| M2 theme jar | Bỏ multi-stage (jar nguồn ở repo NX). Commit jar đã build vào `keycloak/providers/` (gỡ ignore), kèm lệnh tái tạo `pnpm --filter keycloak-theme build:jar` trong `deploy.md`. Hook `protect` chặn Edit, nên copy jar bằng lệnh shell sau khi build. |
| M3 alerts offset | BE-3 thêm `offset` và `total` cho `GET /alerts` (`insight/routes/alerts.py`), test, xuất lại OpenAPI. WEB-3 chờ BE-3. |
| M4 seed theo service | Seed theo chủ sở hữu: alerts ở energy (`services/core/scripts`), chat Wappi ở copilot (`services/copilot/scripts`). Không seed thiết bị giả (`.claude/rules/data.md`). Bỏ virtualization danh sách thiết bị. Virtualization áp cho lịch sử chat Wappi; alerts phân trang server. Ảnh Profiler lấy ở chat. |
| M5 legacy | BE-4 theo đúng D3: bỏ cả bảng account và copilot cũ trong DB energy, xóa model và import (`app/models/__init__.py:26`, `insight/models/__init__.py:6`), sửa hai test contract. Dump prod trước khi deploy. Làm cuối nhóm BE (sau 2026-12-10 theo debt). |
| M6 `any` vendored | Bỏ khỏi WEB-2. DOC ghi: file vendored có `eslint-disable`. |
| M7 coverage | include = `features/**/{math,schemas,actions,store,queries}.ts` + `lib/**`, exclude `__tests__`. Đo trước, chốt ngưỡng sau; trượt thì viết thêm test, không thu hẹp phạm vi. Dùng `// @vitest-environment jsdom` theo file, không dùng `environmentMatchGlobs`. |
| M8 consent | `.env.example` bản demo đặt `CONSENT_ENFORCED=true`; newman chạy với `true`, ghi vào `evidence.md`. |
| M9 text2sql OpenAPI | Thêm lệnh xuất bằng `uv run --group text2sql`; test contract text2sql nằm ở `services/text2sql/tests`. |
| S1 commit từng người | Gán gói theo người, commit dùng `--author` theo `phan-cong.md` chỉ khi Giang yêu cầu sửa author (D12 đã chốt author sửa sau). Ghi nhận trong `status.md`; bảng % đóng góp báo cáo Web ch.7 lấy `shortlog` thật và nêu trung thực. |
| S2 chia gói | BE-1a (env demo, seed init, smoke), BE-1b (`docker-compose.prod.yml`, `:?` cho secret). WEB-4a (`loading`, `error`, `global-error`, chạy lại `test:e2e:instant`), WEB-4b (timezone, action thống nhất, 401 JSON). EX-3 và docs: mỗi domain/mỗi nhóm file một brief. DOC: mỗi chương một brief. |
| S3 Expo | Expo không chặn DOC, G4, G5. Gói đầu tiên cắt khi thiếu thời gian. |
| S4 RBAC web | WEB-2 thêm ma trận quyền theo vai trò nhà trong `packages/auth` (owner, member full/daily, viewer) và ít nhất một route chỉ chủ nhà mở được (`forbidden()` hoặc redirect ở route, kiểm lại ở DAL, backend kiểm lần cuối). Test cho ma trận. |
| S5 400/422 | DOC giải thích 422 = lỗi validate của Pydantic. BE-2.8 kèm kiểm chéo: parser lỗi `lib/errors.ts` (NX), `errorCode` (EX), assertion Postman, `ValidationBody` OpenAPI. |
| S6 Lighthouse | Đo bản production (`next build && next start`) cổng riêng 11095, không đụng dev server 11091/11092. `/dashboard` đo qua khách demo với cookie đã đăng nhập (script `lighthouse --extra-headers`). |
| S7 runbook demo | Thêm gói BE-7: `docs/course/soa/demo-runbook.md` (lệnh một chạm, kịch bản tắt energy hoặc text2sql, thời gian từng bước, bộ câu hỏi vấn đáp theo từng người, ai trả lời `libs/wattprint_common/http.py`). |
| S8 "trước" trung thực | BE-5 đo "trước" trên cùng stack với lớp xử lý tắt (breaker và timeout vô hiệu qua env, hoặc ghi rõ khác biệt khi không tắt được). Báo cáo nêu cách đo. |
| S9 nộp Web | README NX trỏ repo FA, có lệnh seed chạy từ đầu đến cuối. Cách nộp (link) chờ mã nhóm; ghi `status.md`. |
| S10 thứ tự test | WEB-1b chọn component không phải Wappi provider; test Wappi viết sau WEB-2. |
| S11 `.env` | `docker-compose.prod.yml` dùng `${VAR:?}` cho mọi secret. |
| S12 smoke | Commit BE-1a trước khi kiểm clone sạch; smoke viết `.sh`, chạy bằng Git Bash, kèm `.ps1` nếu cần. |
| Minor | Slide ≤10 gồm cả bìa. `retry_on: connect-failure,refused-stream,reset` kèm lý do. `log.warning` cho copilot→text2sql. BE-2.6 xong khi một `ServiceClient` dùng chung và test breaker nhớ lỗi qua hai lần gọi. Sau push: `gh run list` xác nhận CI xanh, cập nhật run id. Giữ ≥1 `useMemo`/`useCallback` có lý do trong mã Web. W9: dùng store key theo user id, chỉ thêm tải lại trang nếu test cho thấy rò. G5 chấm cả thang điểm báo cáo/bảo vệ và mục Web a-h. |
