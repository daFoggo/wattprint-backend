# Trạng thái chạy (cập nhật sau mỗi gói)

## Nạp lại sau compact hoặc /clear (làm đủ trước khi tiếp tục)

1. Đọc `START-PROMPT.md` (quy trình), `decisions.md` (kể cả mục 6), `plan.md` (kể cả mục "Sửa sau G1"), file này.
2. Gọi skill `sdlc:sdlc` (lane L). ponytail mức ultra. Gói code: `superpowers:subagent-driven-development`, brief tối đa 150 lượt công cụ, tối đa 2 subagent cùng lúc, luôn truyền `model` (implementer sonnet, reviewer opus, scout/runner haiku).
3. Trước khi sửa file: `node <plugin-root>/hooks/sdlc.mjs suggest <path>` hoặc đọc skill repo (`wattprint-nextjs:next-mono-base`, `wattprint-fastapi:fastapi`, `wattprint-base` cho Expo). Viết tài liệu: `technical-writing`, `unslop`; sơ đồ: `diagram-design`.
4. Bash tool hỏng (thiếu `block-dangerous.py`): dùng PowerShell.
5. Quota hết: đổi model ngay, ghi vào mục "Bàn giao" dưới đây, khi quota hồi thì model cũ làm nốt.

## Tiến độ

| Gói | Trạng thái | Commit |
|---|---|---|
| G1 | xong, plan đã sửa | |
| 0a baseline Web/Expo, WEB-1a | xong | NX 272c73c, FA 6f2e728 |
| 0a baseline FA (fault, predict, newman) | đang chạy | |

## Bàn giao

WEB-2 (2026-12-09), repo NX, commit 8963d6c, fead46b, 41e9ad0, 66de29b, 69f4342. Đã làm hết bốn mục; quyết định tự đưa ra:
- Zustand: store giữ dữ liệu (threads, loaded, activeId, reaction, consents, asking); fetch, stream và Server Action vẫn ở provider. "Key theo user id" làm bằng `adoptUser` (đổi user thì store rỗng, `CopilotUser` dưới `<Suspense>` ở layout), không remount, vì layout không được `await` session. Provider còn useMemo cho `panel` (có comment lý do).
- RBAC: bỏ hẳn `Role` và `Session.role` (realm role không cấp quyền gì), không chỉ bỏ ba tên. Quyền theo vai trò nhà ở `permissions.ts`; vai trò nhà lấy từ backend (`/homes/current`, thêm `detail` vào `HomeSchema` với default `full`). Route mới `/dashboard/settings/members` (chủ nhà), tab Nhà trỏ chủ nhà tới đó; `Members` tile vẫn hiển thị cho member và viewer. UserMenu hiện email thay cho nhãn vai trò. Không thêm e2e Playwright cho route mới (lệnh cấm).
- Hook: `usePaginatedList<T>`, `useDebouncedValue<T>` trong `apps/dashboard/hooks`, có test. WEB-3 chưa dùng.
- Chưa làm: `DetailSheet` dùng thêm một chỗ ngoài `add-alert.tsx` (không có chỗ hợp lý, không ép; cần thiết kế UI mới). Guard component: ghi ở docs/authentication.md là dự phòng (D10).
- `any`: không còn `any` do nhóm viết (chỉ `filter-bar.tsx` vendored). Thêm `errorCode()` thay 11 chỗ ép `error.body`.

## Thiếu, chờ Giang

Mã nhóm, ngày nộp hai môn, video demo.

BE-4 (2026-12-09), commit 340305d, b953907, 366c420, cff26b5, c47fc90. Xong: seed alerts và chat mô phỏng, demo DLQ, xóa 	b_user_preference và 	b_notification_log, và xóa bảng account và copilot cũ khỏi DB energy (revision c5e9a2d7f1b8, dump ackups/legacy-2026-12-09-b.sql; fixture test của core dùng bảng giả do pytest_configure tạo). Revision 8d3f6b1c4e7 và c5e9a2d7f1b8 chưa áp lên DB dev; container pi tự chạy lembic upgrade head khi khởi động lại. Trước khi deploy prod: chạy lại lệnh pg_dump trong evidence.md. Review R1 BE-4b: eview-be4b.md (xóa test parity account/copilot vì bản sao đã hết).
WEB-3 (2026-12-09), repo NX, 3 commits (alerts paging, copilot virtualization, evidence). Alerts: `?page=`, 20 per page, `X-Total-Count`, Link pager. Wappi thread windowed with `useVirtualRows` (threshold 30). `usePaginatedList` not used: the alerts list is server-paged (docs/data-fetching.md 7.2); Wappi's history list is Hairline ChatHistory (vendored). Not done: 375 px shots (Chrome window maximized, resize ignored), Profiler flame graphs (DOM counts instead). Evidence: wattprint-nextjs/docs/course/web/evidence/evidence.md.

WEB-4a (2026-12-09), repo NX, commits 2dfb89f, 3d17455, b94b4bf và commit docs render-strategy. Xong:
- Không có `loading.tsx`, có chủ ý (D24, quyết định của Giang): mỗi trang bọc từng ô trong `<Suspense>` với skeleton đúng kích thước (`TileSkeleton`, `DeviceListSkeleton`, `ThreadSkeleton`, `PageHeadSkeleton`). Lập luận ở `docs/course/web/render-strategy.md`. Các file `loading.tsx` và `app/__tests__/loading.test.ts` đã bị xóa.
- `error.tsx` đã có sẵn ở landing (i18n vi/en, nút Hairline), không sửa. Thiếu `global-error.tsx` ở apps/web nên đã thêm, kèm test, luật ESLint cho phép chữ trực tiếp ở file này (như dashboard) và `oxc.jsx.runtime` trong vitest của web.
- `/api/copilot/*` hết phiên trả 401 JSON `{code, detail}` qua `requireApiPermission` trong `lib/dal.ts` (test trước, 3 case ở `dal.test.ts` và một case ở `read-routes.test.ts`). Giữ redirect cho `/dashboard/settings/privacy/export` vì đó là link tải trong trang, không phải fetch.
- `docs/course/web/render-strategy.md`: bảng trang, kiểu render, lý do, dòng nguồn, ba link Next.js đã mở bằng WebFetch. Landing SSG, dashboard PPR, Wappi PPR cộng CSR, chưa có ISR theo URL và có giải thích. Sửa chú thích sơ đồ `route-segment-nesting.svg` và `data-fetching.md` §6 cho khớp việc không dùng loading.tsx (D24).
- Kiểm: `pnpm check` xanh (17/17). Chrome với khách demo, dev server 11092: điều hướng 8 trang, thấy skeleton, không lỗi console, `GET /api/copilot/conversations` không cookie trả 401 JSON.
- Bỏ qua `test:e2e:instant`: `docs/advanced-patterns.md` ghi spec `e2e/instant.spec.ts` không có trong repo, và nhiệm vụ cấm Playwright. Loading mới chưa được gate này khóa.
- Chưa làm: coverage chưa chạy (chỉ thêm test, không bỏ mã). Dev server 11092 không chạy lúc bắt đầu, đã tự bật rồi tắt. Hook báo `tests/contract/test_demo_env.py` (backend) vi phạm ruff E501 dòng 1, không phải file của gói này nên chưa sửa.

WEB-4b (2026-12-09), repo NX, commits a5d5e97, 46873bc, e7a3aee, 8d6bb06. Xong:
- D9: `apps/dashboard/lib/time.ts` có `VN_TIMEZONE`, `HOUR`, `DAY`, `localDate`, `localMidnight`, `dateStart` (test ở `lib/__tests__/time.test.ts`: biên 17:00 UTC, đầu/cuối ngày, tháng/năm, không DST). Thay hết literal `Asia/Ho_Chi_Minh` và `+7` trong `apps/dashboard` (i18n/request, billing, copilot, energy, insight, plan, privacy/erase-history, weather); `energy/days.ts` re-export để không đổi nơi gọi. `boundaries.test.ts` giữ literal có chủ ý (so giá trị). Docs: bỏ timezone khỏi `data-fetching.md`, `providers.md`, `performance-optimization.md` và skill `next-mono-base` (hai bản `.agents` và `.claude`). Không sửa `packages/auth` (`Session.calendar` vẫn parse claim `timezone`, không ai đọc) và `apps/web/i18n/request.ts` (app khác, không import được từ dashboard; vẫn một literal).
- W7: `apps/web/app/[locale]/layout.tsx` chỉ truyền `common` và `landing` cho client. Kiểm: `/privacy`, `/terms`, `/en/privacy`, `/` trả 200, không có `legal` trong payload, không MISSING_MESSAGE.
- W9: không thêm code, ghi D23 ở decisions.md (adoptUser đã dọn đủ, test sẵn).
- Action một dạng: `lib/action-result.ts` (`ActionResult<T>`, `ActionFailure`). Dạng đa số là `{ok:true}|{ok:false,error}` (privacy, home, insight). Sửa plan (`code` -> `error`, trang vẫn tự diễn đạt mã), auth (`{error}` -> `{ok:false,error}`, `deleteAccountAction` giữ `household`), cùng nơi gọi và test.
- Mục 5: privacy `setMemberDetailAction`, `removeMemberAction`, `leaveHomeAction` kiểm quyền trước khi parse (test mới). Thêm `refresh()` ở `setConsentAction` (trang privacy đọc consent trên server) và `acknowledgeAlertAction` (test mới). Các action copilot còn lại (đổi tên, xóa, đánh giá) không refresh vì không có RSC nào đọc chúng, chat đọc qua route handler. Catch-all: `dashboard/page.tsx` getWatches chỉ bắt 4xx (`isExpectedDataError`, như dòng getTodayUsual), `crumbs.tsx` bỏ catch (getDevice/getPlanById đã trả null khi 404); test crumbs đổi theo.
- Mục 6 (Pixel 7): bỏ theo lệnh của điều phối, không thêm.
- Kiểm: `pnpm check` 17/17 xanh, 400 test dashboard qua, coverage lines 91.76% (ngưỡng 60).
- Chưa kiểm: Chrome trang tổng quan và thống kê. Backend (cổng 21093) không phản hồi nên nút demo bị ẩn và không vào được dashboard; chỉ kiểm được sign-in (không lỗi console). Giờ hiển thị đúng chỉ có test đơn vị bảo chứng. Lỗi tsc cũ về `loading.tsx` chỉ do `.next/types` cũ của gói khác.

BE-1a (2026-12-09), commit 9f31827, f26d1ae và các commit sau cùng gói. Xong: `docker-compose.yml` mang giá trị demo mặc định cho mọi biến (`${VAR:-demo}`, bỏ hết `:?`; `CONSENT_ENFORCED` mặc định `true`, D19), `.env.example` cùng giá trị, test `tests/contract/test_demo_env.py` chống lệch; container `seed` (giải nén REFIT House 2 từ `dataset/archive.zip` và mô hình, nạp nhà, thêm thành viên daily `refit.house2.daily@...`) và `analytics-setup`, `replay`/`nilm` chờ `seed`; healthcheck cho Keycloak; jar theme commit vào `keycloak/providers/` (jar build 2026-12-05 04:23, trước commit theme cuối 20:12 cùng ngày, máy không có Maven và JDK 21 nên chưa tái tạo); `scripts/smoke_up.sh`; README "Chạy nhanh"; `deploy.md` lệnh tái tạo jar.
CHƯA XONG, việc tiếp theo:
1. Docker Desktop đang treo (500 ở mọi lệnh) sau lần chạy clone sạch; hai stack cùng lúc vượt VM 8 GB (`.wslconfig`). Stack dev `btl-wattprint` có thể đã chết theo (WEB-4b báo cổng 21093 không phản hồi). Cần khởi động lại Docker Desktop; containers dev có `restart: unless-stopped`.
2. Dọn: `cd <scratchpad>\clean-clone && docker compose -p btl-wattprint-clean -f docker-compose.yml -f ..\override.yml down -v --remove-orphans` (scratchpad của phiên BE-1a: `C:\Users\Foggo\AppData\Local\Temp\claude\bee9519bfb5f5659\ca0968c4-f1ea-4c84-92cb-564324a12246\scratchpad`, có `clean_up.ps1 down`), rồi xóa thư mục `clean-clone`. Image `btl-wattprint-clean-*` còn lại.
3. Chạy lại clone sạch KHI stack dev đã dừng hoặc VM có hơn 8 GB: kiểm RabbitMQ unhealthy là lỗi thật hay hết RAM; kiểm `seed` (kết nối Keycloak qua `http://keycloak:11095`, quyền ghi `dataset/`, `app.database` cần thêm biến môi trường nào không), `analytics-setup`, rồi `bash scripts/smoke_up.sh` với `COMPOSE="docker compose -p btl-wattprint-clean" API_PORT=31093 TEXT2SQL_ADMIN_PORT=31101`; đo thời gian có cache và không cache; điền evidence.md và README.
4. Lần `up` tiếp theo trên stack dev sẽ tạo `seed` (chạy lại idempotent, thêm thành viên daily), đổi `CONSENT_ENFORCED` dev từ false sang true vì `.env` dev không đặt biến này.

WEB-5a (2026-12-09), repo NX, commits 39b0d1f and the evidence commit after it. Xong:
- Hook: XOA `usePaginatedList` va `useDebouncedValue` cung test, va dong nhac trong `docs/project-structure.md`. Ly do: `DeviceList` va widget `table` cua Wappi dung Hairline `DataTable`, da co san phan trang (`pageSize` 10) va o tim kiem (`searchable`, dong "khong co thiet bi nao khop") ben trong component vendored; khong co phan trang tay de thay. Dung hook se phai tat phan trang cua DataTable roi ve them Pagination va o tim kiem thu hai, ep hook vao cho khong can. Cac cho khac (alerts) phan trang phia server qua `?page=`. Khong con noi nao hop ly, theo dung chi dan "xoa hook".
- Hieu nang (evidence.md, `perf/`): alerts 240 ban ghi, before (69f4342) vs after (39b0d1f), median 3: Performance 99 vs 98, LCP 1856 vs 1861 ms, TBT 102 vs 138 ms, CLS 0 vs 0, DOM 815 vs 822. KHONG co cai thien (ca hai render 20 dong); pager chi giup toi duoc 220 canh bao con lai. Mot lan "after" bi CLS 0.526 (73 diem), median bo qua. Chat 240 tin (Lighthouse khong mo duoc hoi thoai vi la state, nen do bang Performance API qua Puppeteer, CPU 4x, viewport 412): mo 3916 -> 550 ms, node DOM 11188 -> 1583, heap 11.8 -> 8.7 MB, long task dai nhat 2082 -> 242 ms.
- Gioi han: "before" cach "after" 21 commit, khong chi phan danh sach; so heap la `JSHeapUsedSize` sau GC, khong so sanh duoc voi 60/47 MB cu (DevTools, desktop). Do chat can guest co consent wappi va hoi thoai seed: toi chen mot dong `tb_consent` va seed 240 tin cho guest do trong DB dev (guest tu xoa sau 24 gio).
- Anh: `devices-list-desktop-search.jpg`, `devices-list-desktop-search-empty.jpg` (o tim kiem co san cua DataTable, khong console loi). Trang thai rong cua DataTable la mot dong chu, khong phai Hairline `EmptyState` (vendored, khong sua).
- Kiem: `pnpm check` 17/17 xanh, 394 test dashboard qua. Worktree va cong 11095/11096 da don (thu muc `C:\w` con lai rong vi he thong chan xoa).
- Chua lam: test RTL cho danh sach (khong con hook moi de test); chua kiem 375 px.

EX-1 + EX-2 (2026-12-09), repo Expo, 9 commit (d0813d5 .. c87ac2c). Xong:
- EX-1: gỡ `@tanstack/react-pacer` và `@tanstack/react-form` (pnpm remove, lockfile). Không còn chỗ import. Bỏ mock `@tanstack/devtools-event-client` trong `jest.setup.ts` (chỉ form-core cần), sửa README (stack, bảng phiên bản, đoạn Pacer, peer `react-dom` nay chỉ do gluestack) và 3 chỗ docs/skill nhắc Pacer. Giữ FlashList, victory-native, `react-dom`/`react-native-web` (vẫn là peer của gluestack).
- M4/S7: `useSetActiveHome` (dùng chung cho nhận lời mời và xem nhà demo) gọi `resetQueries` mọi key trừ `householdKeys.home`, nên cache nhà cũ không hiện lại; bỏ invalidate lẻ ở `no-home/index.tsx`. Không đổi cấu trúc key. Test mới ở `household-mutations.test.tsx` (hai ca).
- M7: `auth-error.ts` đọc `email_taken`, `inactive_user` từ `code`; không còn so chuỗi `Inactive user` hay status 409. Test mới cho ca thiếu `code`.
- S1/isGuest: `settings/home.tsx` (isMe) và `settings/notifications.tsx` (isGuest) lấy từ `useMe()`, rơi về store khi chưa có. Hai test "store không có user sau restart". Chưa bỏ `user` khỏi Zustand (account.tsx, index.tsx, app-header đã dùng cách này; `useSessionGate` vẫn đọc `user.id`).
- S2: bỏ nhánh `last_owner` và khóa i18n `home.leave.lastOwner` (nút rời nhà chỉ hiện cho role `member`, nên chủ nhà không bao giờ tới đó; backend trả `home_read_only` cho owner/visitor). `home_read_only` giữ `home.leave.failed`.
- S6: `meQuery` bỏ `staleTime: 0` (dùng 30 s), sửa `docs/data-fetching.md`. S12: `privacy-error.ts` map theo `code` (`forbidden`, `home_owner_required`, `home_read_only`, `demo_home_read_only`); 403 không có `code` rơi về `failed`. S13: `use-home-error.ts` bỏ `Record<string,string>` và cast, `t()` kiểm khóa. S15: tab Wappi dùng `size-10` (StyledImage), `DetailHeader` có hằng `TOP_GAP`.
- (f): backend thêm `code: validation_error` cho 422; `src/lib/http.ts` vẫn đọc `detail` mảng đúng, thêm test.
- X2: không xóa. `use-alert-mutations`, `use-plan-mutations`, `energy/queries`, `use-chart-bar-color`, `collapsing-scroll-view`, `device-icon` chưa có importer production, nhưng EX-3 sẽ nối API thật cho các domain đó; ghi lý do và điều kiện dọn trong `docs/debt.md` (mục 2026-12-09). `household/mock-data.ts` là fixture test, không phải code chết.
- Kiểm: `eslint . --max-warnings 0` exit 0, `tsc --noEmit` exit 0, `jest --ci` 101 suite / 783 test qua (baseline 774, thêm 9). `pnpm format:check`, `expo-doctor` và kiểm trên máy thật chưa chạy.
- Chưa làm: S5 (bảng `code` -> i18n cho `errorMessage`, không thuộc danh sách gói), S1 gốc rễ (bỏ `user` khỏi store), T1 (test cho 8 module), kiểm thiết bị (hai thay đổi UI nhỏ: icon Wappi, header chi tiết). Jest báo "worker failed to exit gracefully" khi chạy một file riêng (có từ trước, `QueryClient` gcTime); dùng `--forceExit` khi chạy lẻ.
## Handoff R1 fixes (web)
- 401 từ chat Wappi nay báo "session" (test mới trong copilot-provider.test.tsx). D24 ghi vào decisions.md, status.md và sơ đồ route-segment-nesting đã sửa cho khớp.
- Hook generic thứ hai: `useDebouncedValue<T>` (apps/dashboard/hooks) dùng thật ở ô tìm người trong `Members` (privacy). Chỉ hiện từ 8 thành viên, `EmptyState` khi không khớp, vi/en, test RTL. Không đặt vào danh sách Wappi hay thiết bị vì ChatHistory và DataTable đã có tìm kiếm riêng. Kept (4 mục cố định) không có tìm kiếm có chủ ý.
- perf/measure.mjs ghi alerts-runs.jsonl, bỏ if trùng, bỏ BOM ở 6 file. `pnpm check` 17/17 xanh.

BE-5 (2026-12-09), DUNG GIUA CHUNG theo lenh Giang. Da lam:
- Them `docs/course/soa/api/fault_breaker.py` + `fault_breaker.sh <energy|text2sql>`: dung `ServiceClient` that tu container copilot, pause container dich, do 5 pha (before; during breaker bat voi call 1-5; half-open sau 10 s; breaker tat; bulkhead max_concurrent=4 voi 10 call song song; after). Chay bang Git Bash, can `$env:MSYS_NO_PATHCONV='1'` (neu khong `/tmp/...` bi doi thanh duong dan Windows va script treo).
- "Truoc" THAT (image cu 2026-12-04, chua co fix half-open `04255f2`): `fault-energy-raw.txt`, `fault-text2sql-before-raw.txt` (cung thu muc nay). Ket qua hai kich ban giong nhau: before 200 trong 3-28 ms; pause: call 1 va 2 deu 504 sau 6,6 s (3 lan thu x 2 s + backoff; call 2 van thu du 3 lan du breaker da mo, dung loi half-open cu), call 3-5 503 trong 0 ms; sau 10 s thu half-open that bai van mat 6,6 s (504) roi mo lai (call 7 503, 0 ms); tat breaker: 3 call deu 504 6,6 s; bulkhead 10 call dong thoi: 4 x 504 sau 2,0 s, 6 x 503 sau 0 ms; unpause: call dau 200 sau 5-8 ms, breaker dong ngay (cua so mo da het).
- Build lai image (`docker build -f services/core|account|notification|copilot/Dockerfile -t btl-wattprint-<ten>`; core gan 3 tag api/insight/replay) tu HEAD va tao lai api, insight, replay, account, notification, copilot bang `docker compose up -d --no-build --no-deps ...`. Gio `CONSENT_ENFORCED=true` o api va account (da kiem `printenv`). Container dev giu image cu 4 ngay truoc do, nen "truoc" chi do duoc khi chua build lai. Image cu da mat tag.
- Moi container btl-wattprint healthy (keycloak va qdrant khong co healthcheck trong container dang chay, chi `Up`). text2sql chua build lai (image cu 4 ngay).
CHUA LAM (tiep BE-5):
1. Chay lai `fault_breaker.sh energy` va `text2sql` tren image moi (Git Bash, `MSYS_NO_PATHCONV=1`), ky vong: call 2 chi mat ~4,4 s (dung vong thu khi breaker mo), half-open that bai ~2,0 s thay vi 6,6 s. Luu dau ra vao `fault-*-after-raw.txt`. Co the dung `fault_m7.sh energy|text2sql` (dung baseline-fa.md muc 4) cho phan gateway.
2. newman 4 bo voi `CONSENT_ENFORCED=true` (lenh o evidence.md muc baseline, 3 ca consent ky vong xanh), cap nhat `docs/course/soa/api/newman-run.txt`.
3. Viet `docs/course/soa/api/fault-results.md` (hien con so 02-03/12 cu) va them lenh tai lap vao `evidence.md`. Phai ghi ro: "truoc" = image 2026-12-04 khong phai tat breaker qua env; hai chuoi `before` 3-28 ms la goi truc tiep ServiceClient tu copilot, khong qua gateway; pause != stop (stop cho ConnectError nhanh, xem baseline-fa.md muc 4).

WEB-5 (2026-12-09), repo NX, commits d102938, 5cf2a70, 86a9313. Xong:
- Tài liệu môn Web dưới `docs/course/web/`: thêm 8 tệp mới `01-typescript.md`, `02-react-patterns.md`, `03-state-management.md`, `04-performance.md` (tái dùng `evidence/evidence.md`, không lặp số liệu), `05-testing.md`, `06-auth-rbac.md`, `07-backend-api.md`, `09-architecture-decisions.md` (Ngoài ra, đề tự chọn và tóm tắt W1-W11); bổ sung JSON-LD và lệnh tái lập vào `render-strategy.md` (nhóm 8). Mọi tệp đều có yêu cầu đề, `path:line` đã kiểm trực tiếp, link docs chính thức đã mở, và lệnh tái lập.
- Viết lại `docs/course/web/requirement-map.md` từ đầu theo số đo thật 2026-12-09 (`pnpm -r test`: 97 tệp / 468 test; dashboard coverage: 91,76% lines trên 80 tệp / 399 test; 165 commit của 3 tác giả). Ghi trung thực các giới hạn: không có `loading.tsx` có chủ ý (D24), phân trang cảnh báo không tăng điểm Lighthouse (99 vs 98) còn virtualization chat Wappi giảm 3 916 -> 550 ms, chỉ có 2 hook generic tự viết (`useVirtualRows`, `useDebouncedValue`), `DetailSheet` dùng 1 chỗ, chưa có flame graph Profiler và ảnh 375 px, chưa có biên bản duyệt đề tự chọn trong repo.
- Cập nhật `README.md`: thêm bảng tài khoản demo cho đủ 6 vai trò (owner, member full, member daily, viewer khách demo, admin realm `wattprint`, admin Keycloak `master`) lấy từ `demo_homes.toml` và `wattprint-fastapi/README.md`, lệnh seed nhà demo và dữ liệu mô phỏng 240 dòng, trỏ repo backend `wattprint-backend` (`wattprint-fastapi`), và ghi chú tên repo nộp `<MãNhóm>_LTWNC_CuoiKy`.
- Đồng bộ 4 tài liệu repo theo W1-W11 (`docs/adding-a-feature.md`, `docs/project-structure.md`, `docs/authentication.md`, `docs/data-fetching.md`): thay `"use cache: private"` + `updateTag` thành `React.cache` + `refresh()`, thêm ngoại lệ Wappi dùng Route Handler + `connection()`, thêm lý do refresh token trong `proxy.ts` đối chiếu `16-proxy.md`.
- Kiểm: script kiểm đường dẫn và liên kết trên 229 tham chiếu trong `docs/course/web/*.md` và `README.md` (227/227 đường dẫn tracked tồn tại và đúng số dòng; 2 tham chiếu còn lại là `apps/web/.env.local` do gitignore); `pnpm check` 17/17 task xanh, `pnpm -r test` 97 tệp / 468 test qua, `pnpm --filter dashboard test:coverage` 91,76% lines. Chú thích cũ ở `apps/dashboard/lib/http.ts:79` (nhắc RFC 7807 thay vì `{detail, code}`) chỉ ghi nhận trong `07-backend-api.md` và `requirement-map.md`, không sửa mã `apps/`.
- Chưa kiểm: không chạy `pnpm build` hay trình duyệt; không chạm `AGENTS.md`.

## BE-1b, BE-6, BE-7 (worker, 2026-12-09)

| Mục | Commit | Đã kiểm | Chưa kiểm |
|---|---|---|---|
| BE-1b `docker-compose.prod.yml`, `tests/contract/test_prod_compose.py`, `docs/system/deploy.md` | d3d6cec | `docker compose -f docker-compose.yml -f docker-compose.prod.yml config` với bí mật giả; 8 contract test qua (`uv run pytest tests/contract/test_prod_compose.py tests/contract/test_demo_env.py -q --noconftest`); đột biến (đưa lại giá trị demo) làm test đỏ; ruff sạch | Chưa khởi động stack prod; chưa thử với database ngoài thật |
| BE-6 sửa tài liệu backend | 9f64cb7 | Từng dòng sửa đối chiếu với code (path:line); số op đếm lại (account 18, energy 30, copilot 9, notification 4, text2sql 63); link tương đối của 8 tệp md, 0 hỏng | Không chạy lại Newman; không đo lại thời gian |
| BE-7 `docs/course/soa/demo-runbook.md` | 0283e50 | Mọi số lấy từ `api/fault-results.md`, `fault-energy-raw.txt`, `fault_breaker.py`; path:line đã mở | Không dừng, pause container nào; thời gian dựng máy sạch và phát lại DLQ chưa đo; tên người trả lời bảo vệ để trống (chỉ có mảng A/B/C) |

Còn lại: BE-5 (Newman với `CONSENT_ENFORCED=true`, chạy lại lỗi) thuộc gói khác.

EX-3 (2026-12-09), repo EX, commits 905756e (billing), 8c2a6de (devices). Chưa chạy gì trên điện thoại hay emulator, chỉ có `pnpm check` và `pnpm format:check`. Xong:
- Billing nối API thật: `GET /billing/current` ghép với `GET /billing/forecast` (`src/features/billing/api.ts`), `GET /billing/history` cho `pastBillsQuery`. Mã `forecast_unavailable` (404) không ném lỗi mà thành `missingData: true`, màn Đang dùng hiện trạng thái "Chưa có số đo". Mọi lỗi khác ném ra. Xóa `billing/mock-data.ts`, `bill-selectors.ts` và test của nó (`costOf` không còn nơi dùng, backend tự tính tiền). Các trường app không ai đọc (`previousSameDayCost`, `forecastLow/High`, `vatRate`, `day`, `days`) bỏ khỏi schema.
- Devices nối `GET /energy/devices` (`src/features/devices/api.ts`): `type` ngoài 7 mã app có icon thành `unknown`, `confidence` đọc từ `estimate.level` (null khi backend không có estimate, nên schema đổi thành `nullable`). Màn Đang dùng đọc danh sách này. `deviceQuery` (chi tiết) vẫn mock vì chưa có màn nào dùng.
- Test: `billing/api.test.ts` (4), `devices/api.test.ts` (2); `now.test.tsx` seed hóa đơn và thiết bị vào cache thay cho mock; `mock-consistency.test.ts` bỏ phần hóa đơn.
- Kiểm: `pnpm check` xanh (102 suite, 786 test), `pnpm format:check` xanh. Chạy lại: `pnpm check && pnpm format:check` trong `wattprint-expo`.

Còn mock, không nối, kèm lý do (không đoán endpoint):
| Domain | Lý do |
| --- | --- |
| energy | Không màn nào dùng (tab Thống kê là "sắp có"). Backend `GET /energy/series` trả công suất thô (`avg_w`, `energy_wh`), phải gộp theo giờ/ngày/tuần phía app; không có endpoint cho `standby`; `GET /insights/cohort` trả percentile P10-P90 chứ không có `deltaPct`/`percentile` của app. Nối bây giờ chỉ thêm mã chết. |
| alerts | Không màn nào dùng. Backend có `GET/PATCH /insights/alerts` và `/insights/watches`, nhưng app chưa có màn hộp thư để kiểm. |
| plan | Màn Đang dùng đọc `suggestions` (tiết kiệm thấp/cao) và `running.saved/target`; backend `GET /insights/plans/current` trả kế hoạch có `actions`, `days`, không có danh sách gợi ý hay mục tiêu tiền. Cần quyết định mô hình trước khi nối. |
| copilot | Chat stream SSE, cần parser riêng, không vừa gói này. |
| devices (chi tiết) | `GET /energy/devices/{device_id}` có `days`, `power`, `cycles`; chưa có màn chi tiết. |
- `docs/debt.md`: hàng `billing/queries.ts` đổi lý do (đã gọi API thật, chưa màn lịch sử hóa đơn). Các hàng alerts, plan, energy, `device-icon`, `collapsing-scroll-view` giữ nguyên vì vẫn chưa có nơi import thật.

BE-5 xong (2026-12-09, resume):
- Chạy `fault_breaker.sh energy` và `text2sql` trên image HEAD: `fault-energy-after-raw.txt`, `fault-text2sql-after-raw.txt`. Kỳ vọng đúng: lời gọi 2 còn 4,2 s (trước 6,6 s), half-open 2,0 s (trước 6,6 s); breaker, bulkhead, hồi phục không đổi. Text2sql dùng image cũ nhưng `ServiceClient` nằm ở copilot nên kết quả không phụ thuộc.
- Newman 4 bộ với `CONSENT_ENFORCED=true` (kiểm `printenv`): 23/24/25/16 assertion, 0 lỗi, 3 ca consent xanh. `newman-run.txt` ghi lại (cổng 21093).
- `fault-results.md`: THÊM hai mục cuối (M8 trước/sau, Newman), không viết lại phần cũ vì `demo-runbook.md` và các chương trích số dòng cũ. Ghi rõ: "trước" = image 04/12, gọi trực tiếp `ServiceClient` không qua gateway, pause khác stop. Lệnh tái lập ở `evidence.md` mục BE-5.
- MÂU THUẪN cần gói docs sửa: `demo-runbook.md:58` (lời gọi 2 là 4,2 s, không phải 6,6 s) và `:60` (half-open thử 2,0 s, không phải 6,6 s); bảng dùng số của `fault-energy-raw.txt` (image cũ), nên đổi sang `fault-energy-after-raw.txt` (dòng thô: 9-10, 15-16 của tệp mới). Tôi không sửa tệp này.
- Cuối: mọi container btl-wattprint healthy (qdrant không có healthcheck). Chưa làm: không build lại image text2sql, không đo qua gateway (`fault_m7.sh`).
## Cắt Expo (D25, 2026-12-09)
EX-3 còn lại, EX-4 bảng yêu cầu và mọi việc Expo khác bị bỏ khỏi kế hoạch. Chỉ còn: sửa R1 của EX-3 và docs/course/README.md ngắn trong repo Expo. Báo cáo mô tả app như một phần của hệ thống, ghi đúng phần mock.

### R1 fixes (worker, 2026-12-09)

| Mục | Commit | Cách sửa | Đã kiểm | Chưa kiểm |
|---|---|---|---|---|
| MUST 1 sao lưu và cập nhật trên bản server | 3128f0e, cb9faa0 | `deploy/backup.sh`: dump `db` qua compose nếu container chạy, ngược lại `pg_dump` trên `DATABASE_URL` (bỏ `+asyncpg` và `?query`); đọc cả `.env.prod`. `COMPOSE_FILE` thêm vào `.env.prod.example` và `deploy.md` | `tests/contract/test_backup_script.py` (hai nhánh, `docker` và `pg_dump` giả, chạy bằng Git Bash); compose đọc `COMPOSE_FILE` từ `--env-file` (lệnh `config`, trên Windows báo lỗi dấu `:` vì dấu phân cách là `;`, Linux dùng `:`) | Chưa chạy với PostgreSQL thật ngoài compose; `pg_dump` của máy chủ chưa thử; restore cho DB ngoài chỉ có hướng dẫn |
| SHOULD 2 SMTP | 3128f0e | `SMTP_PORT`, `SMTP_STARTTLS` (notification, Keycloak), `SMTP_AUTH` (Keycloak) dùng `${..:?}`; `DEMO` trong `test_prod_compose.py` bắt thêm `1025`, khóa Fernet 43 ký tự + `=`, `SMTP_AUTH/STARTTLS:-false` | test đỏ trước khi sửa overlay (5 khóa), xanh sau; regex thử với khóa mẫu | |
| MINOR 3 XFF | 3128f0e | `XFF_TRUSTED_HOPS: ${XFF_TRUSTED_HOPS:-1}` trong override envoy | `docker compose config` không chạy lại với bí mật giả | Chưa dựng stack |
| MINOR 4 COPILOT_DB_PASSWORD | cb9faa0 | migration đặt mật khẩu role từ biến này (`foundation.py:22,54-57`); bảng ghi phải bằng mật khẩu trong `COPILOT_DATABASE_URL` | đọc code | |
| MINOR 5 chữ cũ | cb9faa0 | `deploy.md` cổng loopback và script, bảng legacy đã xóa (`c5e9a2d7f1b8`); `target.md` account 18 (demo 6, user 6, home 6; 3 route `/internal` ngoài OpenAPI), 61 route công khai, 22 container | `rg -c '^@router\.'` trên `account_service/routes`; `docker compose config --services` = 22; link check 0 hỏng | |
| Runbook theo BE-5 | commit "runbook breaker timings" | lời gọi 2: 4,2 s; half-open: 2,0 s; dẫn `fault-energy-after-raw.txt` và `fault-results.md:185-196` | số đối chiếu với tệp thô sau | Không chạy lại lệnh dừng container |

EX-4 (2026-12-09), repo EX, commit fd144df. Theo chỉ đạo cắt phạm vi (bỏ bảng đối chiếu M1-M8/D1-D19), chỉ tạo `docs/course/README.md`: tóm tắt ứng dụng Android trong hệ thống (gọi cổng Envoy, đăng nhập Keycloak PKCE và khách demo, năm tab), ngăn xếp kỹ thuật, cách chạy trên Pixel 8a, tài khoản demo, và liệt kê trung thực 7 miền đã nối API thật (auth, profile, household, privacy, notifications, billing, danh sách devices) cùng 5 phần còn mock (chi tiết devices, energy, alerts, plan, copilot). Không nhận đáp ứng yêu cầu đề thi. Kiểm: `pnpm format:check` thoát mã 0, `pnpm exec jest --ci scripts/docs-links.test.ts` qua 95/95 test, kiểm toàn bộ 28 tham chiếu `path:line` đều tồn tại và đúng số dòng. Chưa kiểm: `pnpm check` toàn bộ bị gián đoạn do phiên khác đang sửa dở `src/screens/now/now.test.tsx`; chưa chạy `npx expo-doctor` hay kiểm trên thiết bị thật.

EX-3 sửa sau R1 (2026-12-09), repo EX, 5 commit sau 8c2a6de (cc90234 và bốn commit nhỏ kế tiếp, xem `git log`). Chưa chạy trên điện thoại. Xong:
- MUST 1: backend chưa có dự báo khi dưới 7 ngày đủ số đo (404 `forecast_unavailable`), nhưng nhà vẫn có kWh. `missingData` chỉ còn đẩy ra trạng thái "Chưa có số đo" khi `kwhToDate === 0`. Khi có kWh mà chưa có dự báo, `toBill` đặt `forecastKwh` bằng kWh đã dùng, màn Đang dùng vẫn vẽ thang bậc, gợi ý và công suất, tiêu đề dùng khóa mới `now.noForecast` (vi + en), nhãn trợ năng `now.tierChartNoForecast`, không bao giờ hiện "≈ 0 đ". Test `now.test.tsx` đã sửa (ca rỗng nay là 0 kWh) và thêm ca 40 kWh chưa có dự báo.
- SHOULD 2: `billing/api.test.ts` mock `request` chạy `schema.parse` như client thật; thêm ca đổi tên `next.on` và ca `tiers` chỉ 5 phần tử đều bị từ chối.
- SHOULD 3: `docs/architecture.md` và `.claude/skills/wattprint-base/references/architecture.md` ghi billing và danh sách thiết bị gọi API thật, phần còn lại là mock.
- MINOR 4: chú thích ở `devices/schemas.ts` rằng `periodKwh` là tháng lịch (`month_kwh`), không phải chu kỳ hóa đơn.
- MINOR 5: thêm test yêu cầu hóa đơn lỗi (500) hiện trạng thái lỗi có nút "Thử lại" và không hiện tiêu đề dự báo. Không thêm ca paused/retry-thành-công: test dùng `apiClient.request` mock không chạy schema và client test để `retry: false`, nên ca đó chỉ kiểm lại mock.
- Kiểm: `pnpm check` xanh (102 suite, 790 test), `pnpm format:check` xanh.
- Theo lệnh cắt Expo của điều phối, không nối thêm domain nào (energy, alerts, plan, copilot giữ mock như đã ghi ở mục EX-3 trên).

D26: mã nhóm đã có (Web RIPT1411-20261-02 nhóm 05; SOA INT1448-20261-01 nhóm 06). Chỉ còn thiếu ngày nộp và video.

WEB-5 R1 fixes (2026-12-09), repo NX, commits 18b65ee, ef7ea09, 2172994. Xong:
- MUST 1: viết lại mục `DetailSheet` trong `docs/course/web/02-react-patterns.md` và dòng 2 `requirement-map.md` theo đúng code (`DetailSheetContext` giữ `storageKey`, `width`, `onWidthCommit`; `add-alert.tsx:102-125` chỉ dùng 3 phần `Content`/`Header`/`Close` với thẻ `div` cuộn thường; 5 phần hai cột `Split`/`List`/`Main`/`PaneHeader`/`PaneBody` chưa dùng ở đâu); đổi trạng thái nhóm 2 sang **Một phần**.
- MUST 2: sửa `docs/course/web/render-strategy.md` nêu đúng 6 tệp test thật của `apps/web` (`global-error.test.ts`, `seo.test.ts` kiểm `jsonLd` và `sectionHref`, `legal.test.ts`, `rewrites.test.ts`, `multi-zone.test.ts`, `wappi-steps.test.ts`; ghi rõ chưa có test riêng cho `sitemap.ts` và `robots.ts`).
- SHOULD 3: hoàn tất đồng bộ W1 (`refresh()` và `React.cache`) ở `docs/data-fetching.md:378,449`, `docs/advanced-patterns.md:152,159`, `.claude/rules/dashboard-data.md:17`, `.agents/skills/next-mono-base/{SKILL.md,references/{caching,mutations,project-structure}.md}` và bản sao `.claude/skills/next-mono-base/`. Kiểm `diff -rq --strip-trailing-cr -x impeccable .agents/skills .claude/skills` ra rỗng (exit 0).
- SHOULD 4 và mã nhóm: bổ sung vào `requirement-map.md` các mục đề còn thiếu (PostgreSQL/TimescaleDB + SQLAlchemy ORM, không dùng dữ liệu giả cứng cho chức năng chính, phân công từ `wattprint-fastapi/docs/course/phan-cong.md`, trạng thái link triển khai Vercel và `*.ript.vn`); thay toàn bộ placeholder `<MãNhóm>_LTWNC_CuoiKy` trong `README.md` và `requirement-map.md` bằng `RIPT1411-20261-02_LTWNC_CuoiKy` (lớp `RIPT1411-20261-02`, nhóm 05).
- MINOR 5-9: sửa mô tả anatomy feature ở `02-react-patterns.md`, tên bảng `tb_savings_plan` (`model_savings_plan.py:35`) ở `09-architecture-decisions.md`, giải thích 13 trang `X-Total-Count` (240 mô phỏng cộng cảnh báo có sẵn) ở `04-performance.md` và `requirement-map.md`, sửa `docs/course/web/evidence/evidence.md` (`useDebouncedValue` còn dùng ở `members.tsx:51`, bỏ 2 ảnh `devices-list-desktop-search*.jpg` không có trong thư mục), thu hẹp câu `queries.ts` ở `06-auth-rbac.md` (trừ `features/auth/queries.ts`).
- Kiểm: `diff` giữa `.agents/skills` và `.claude/skills` rỗng; kiểm đường dẫn trên `docs/course/web/*.md`, `evidence.md`, `README.md` (233 tham chiếu: chỉ còn 2 đường dẫn của repo FA và 2 `.env.local` gitignore); `pnpm check` 17/17 xanh. Không chạm `AGENTS.md`, `docs/course/web/report/` hay `ssr-leak.mjs`.


SOA-A (2026-12-09), repo FA, commit cab147a. Xong:
- Tạo `docs/course/soa/report/ch02-bai-toan.md` (M1, 2.307 từ, 2 bảng, Hình 2.1): bài toán thực tế, 5 nhóm người dùng, 10 quy tắc nghiệp vụ kèm mã HTTP/code và `path:line` đã đối chiếu trực tiếp, luồng nghiệp vụ chính 3 chặng trỏ tới `docs/course/ba/business-flows.md`, ghi rõ giới hạn REFIT mô phỏng và Expo (D25).
- Tạo `docs/course/soa/report/ch03-kien-truc.md` (M2, M7, 4.205 từ, 4 bảng, Hình 3.1): sơ đồ kiến trúc 1 trang, bảng 5 dịch vụ - dữ liệu - trách nhiệm - số route (18/30/9/4 qua Envoy = 61; 63 nội bộ `text2sql`), lý do phân rã, CSDL riêng (`check_ownership.py`: 0 FK, 0 SQL, 0 import; 2 role `owner`/`*_app`), vai trò Envoy (fail-closed `ext_authz`, không `outlier_detection`), ngăn xếp công nghệ và triển khai 22 container (`docker-compose.yml` và `docker-compose.prod.yml`), bảng 10 quyết định thiết kế.
- Tạo 2 sơ đồ theo `diagram-design` (`img/ch02-luong-chinh.{svg,png}`, `img/ch03-kien-truc-tong-the.{svg,png}`), đạt `self_check.py`, `verify_geometry.py` (0 lỗi) và đã duyệt ảnh PNG trực quan.
- Kiểm: `docker compose config --services` = 22, `check_boundaries.py` và `check_ownership.py` xanh, đếm OpenAPI 5 tệp khớp số liệu, toàn bộ đường dẫn `path:line` tồn tại và trong phạm vi dòng, 0 em-dash, 0 cụm văn AI. Chưa kiểm: không chạy `docker compose up` trên máy sạch hay dựng `.docx` (thuộc bước sau).

## WEB-R: Web report chapters 2-8 (2026-12-09)
- Done: `wattprint-nextjs/docs/course/web/report/ch02..ch08` + `img/`, committed in NX (`docs(report): web report chapters 2-8 ...`). About 5 800 words plus 5 figures/screenshot sheets and 10 tables: probably 1 to 2 pages over the 17-page budget (ch2-8); measure after the .docx build and trim ch4/ch5 first.
- Ran again: `pnpm -r test` 468 pass, `test:coverage` 91.76% (635/692), store/provider tests 10 pass, new `evidence/ssr-leak.mjs` (finding: Zustand v5 `renderToString` does not leak, `getState()` of a module-level store does).
- 375 px shots: Claude in Chrome `resize_window` does not change `innerWidth` and popups are blocked, so `evidence/shot.mjs` (puppeteer-core, real guest button flow) took them; Wappi shot stops at the consent dialog.
- Not verified: Ch7 task rows are inferred from commit scopes, not self-declared; the team must confirm the percentages. Ch1 must cite ch2-8 headings. Perf numbers were copied from `evidence.md` (not re-measured). Dev server I started on 11092 was stopped.

SOA-C (2026-12-09), repo FA, commit 047236e. Xong: viết `docs/course/soa/report/{ch06-do-tin-cay,ch07-trien-khai-kiem-thu,ch08-danh-gia,phu-luc}.md` và sơ đồ máy trạng thái `img/breaker-states.{html,svg,png}` (tất cả chữ >= 11px, qua `self_check.py`, `verify_geometry.py` 0 finding, đã xem ảnh PNG). Đã áp chỉ đạo bổ sung: bỏ phần phân công hỏi đáp vấn đáp khỏi `phu-luc.md` (chỉ giữ bảng Postman 60 request, hướng dẫn chạy và danh mục 5 tệp OpenAPI 129 op), giữ ngày báo cáo 09/12/2026. Kiểm chứng trên HEAD: `ruff check`, `ruff format --check` (785 files), `check_boundaries.py`, `check_ownership.py` (0/0/0), `docker compose config --services` (22), `pytest --collect-only` trong container `api` (1360/1385, 25 deselected), `gh run list --limit 5` (run `48171174316` xanh). Chưa làm: không dựng `.docx`, không chạy lại dừng/pause container hay dựng máy sạch.

## SOA-B (ch 4, 5) xong
- Files: `docs/course/soa/report/ch04-api-gateway.md`, `ch05-giao-tiep.md`, `img/h4-1-*`, `img/h5-1..4-*`, `docs/course/soa/api/count_openapi.py` (đếm Bảng 4.1).
- Đã chạy lại: 23 test (`test_http_client`, `test_events`), curl vào gateway, `count_openapi.py`. Không chạy lại: `fault_*.sh` (pause/stop container dùng chung), DLQ BE-4; số lấy từ `fault-results.md`, `evidence.md`.
- `requirement-map.md` ghi lỗi gateway là `{code, message}`; thực tế `{code, detail}`. Có thể trùng `img/breaker-states.*` của worker khác với Hình 5.1.

WEB-5 R2 fixes (2026-12-09), repo NX, commit 56943fc. Xong:
- MUST 1: sửa `docs/course/web/02-react-patterns.md` và dòng 2 `requirement-map.md` nêu chính xác `DetailSheetContext` chỉ cấp `storageKey`, `width`, `onWidthCommit` cho `DetailSheetResizeHandle` nội bộ (`detail-sheet.tsx:117,126`), 7 phần xuất khẩu còn lại không đọc Context; lý do Compound Component dựa trên ghép khe (slot composition). Giữ trạng thái nhóm 2 là **Một phần**.
- MINOR 14: cập nhật `docs/course/web/evidence/evidence.md`, `04-performance.md`, và `requirement-map.md` (dòng 4 và dòng giao diện di động) ghi rõ ảnh 375 px đã được chụp bằng `docs/course/web/evidence/shot.mjs` (`puppeteer-core`) tại `docs/course/web/report/img/h6-*-375.png`; kiểm thủ công trên điện thoại thật vẫn chưa làm.
- MINOR 15: chạy lại `git rev-list --count HEAD; git shortlog -sne HEAD` trên cả ba repo và cập nhật số thật vào `requirement-map.md` và `09-architecture-decisions.md` (trước commit này: NX 174 = 123/26/25, FA 404 = 236/85/83, EX 212 = 137/38/37).
- Kiểm: `pnpm check` 17/17 xanh; không chạm `AGENTS.md` hay `docs/course/web/report/`.
