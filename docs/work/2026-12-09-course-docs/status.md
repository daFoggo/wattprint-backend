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
- `loading.tsx` có kích thước đúng cho tổng quan, thiết bị (list và `[id]`), hóa đơn, thống kê, cảnh báo, kế hoạch (phủ cả history và `[id]`), cài đặt (dưới layout đã có head và tab), Wappi. Dùng `TileSkeleton`, `DeviceListSkeleton`, `ThreadSkeleton` có sẵn, thêm `PageHeadSkeleton`. Landing không có route động nên không thêm `loading.tsx`. Test render ở `app/__tests__/loading.test.ts`.
- `error.tsx` đã có sẵn ở landing (i18n vi/en, nút Hairline), không sửa. Thiếu `global-error.tsx` ở apps/web nên đã thêm, kèm test, luật ESLint cho phép chữ trực tiếp ở file này (như dashboard) và `oxc.jsx.runtime` trong vitest của web.
- `/api/copilot/*` hết phiên trả 401 JSON `{code, detail}` qua `requireApiPermission` trong `lib/dal.ts` (test trước, 3 case ở `dal.test.ts` và một case ở `read-routes.test.ts`). Giữ redirect cho `/dashboard/settings/privacy/export` vì đó là link tải trong trang, không phải fetch.
- `docs/course/web/render-strategy.md`: bảng trang, kiểu render, lý do, dòng nguồn, ba link Next.js đã mở bằng WebFetch. Landing SSG, dashboard PPR, Wappi PPR cộng CSR, chưa có ISR theo URL và có giải thích. Sửa chú thích sơ đồ `route-segment-nesting.svg` và `data-fetching.md` §6 vì loading.tsx nay được dùng.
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