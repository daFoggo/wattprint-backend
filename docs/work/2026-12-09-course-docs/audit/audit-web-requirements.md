# Audit wattprint-nextjs so với đề Lập trình Web nâng cao

Ngày kiểm: 2026-12-09. Chỉ đọc, không sửa repo. Phạm vi: `wattprint-nextjs` (apps/dashboard, apps/web, apps/keycloak-theme, packages/auth, ui, ui-patterns, typescript-config, eslint-config), backend `wattprint-fastapi` chỉ ở mục 6 và 7. Đề: `docs/course/web/de-bai-web.pdf` (7 trang, đọc đủ). Kiến trúc C (Next.js + backend REST riêng; FastAPI thay NestJS, Keycloak thay Auth.js, đã được chấp nhận).

Đường dẫn tương đối tính từ `wattprint-nextjs/`, trừ khi ghi `fastapi:`.

Mức kết luận: **Triệt để** (nhất quán toàn dự án), **Lẻ tẻ** (có chỗ có chỗ không), **Chưa có**. Cột "Đúng chuẩn?" đánh giá riêng với "Phủ rộng?".

## 0. Lệnh đã chạy và số liệu thật

| Lệnh | Kết quả |
|---|---|
| `pnpm -r test` | xanh. dashboard 300 test / 56 file; auth 34 / 7; web 20 / 5; ui 10 / 4; ui-patterns 0 (`--passWithNoTests`); keycloak-theme không có script test. **Tổng 364 test / 72 file** |
| `pnpm exec vitest run --coverage` (apps/dashboard) | **lỗi** `MISSING DEPENDENCY Cannot find dependency '@vitest/coverage-v8'`. Không có `coverage` trong cả 3 `vitest.config.ts` |
| grep `package.json` mọi workspace | không có `zustand`, `@reduxjs/toolkit`, `@testing-library/*`, `jsdom`, `happy-dom`, `@vitest/coverage-*`, `@tanstack/react-virtual`, `react-window`. `@reduxjs/toolkit` trong `pnpm-lock.yaml:7546` chỉ là phụ thuộc bắc cầu của `recharts@3.8.0` |
| `git log` | 132 commit trên `main`, 3 tác giả: dafoggo 81, hlee1405 26, tranglou1003 25. Chỉ 1 merge commit, chỉ có nhánh `main` |

## 1. Kết luận 8 nhóm + phần ngoài ra + nộp bài

| # | Nhóm | Kết luận | Chỗ thiếu chính |
|---|---|---|---|
| 1 | TypeScript | Triệt để (gần đủ) | 1 `any` không có lý do, chỉ có `eslint-disable` (`packages/ui/src/components/hairline/filter-bar.tsx:61-62`, code vendored) |
| 2 | Kiến trúc & pattern React | Lẻ tẻ | **0 hook generic do nhóm viết**; 2 hook generic duy nhất nằm trong code Hairline vendored. Compound component chỉ 1 bộ, 1 nơi dùng. Không có HOC, render props |
| 3 | State toàn cục | **Chưa có** | Không Zustand/Redux. Context đang chứa state đổi liên tục (luồng chat) |
| 4 | Hiệu năng | Lẻ tẻ | Không có danh sách ≥200 dòng có phân trang/virtualization thật; không có Lighthouse trước/sau |
| 5 | Kiểm thử | Lẻ tẻ | Không RTL, không test tương tác; coverage không chạy được |
| 6 | Xác thực & phân quyền | Lẻ tẻ | Web chỉ dùng 1 quyền `account:view`; route layer chỉ chặn chưa đăng nhập, không chặn theo vai trò; route handler trả redirect thay vì 401 |
| 7 | Backend & API | Lẻ tẻ | Định dạng lỗi chưa thống nhất (422 của FastAPI là mảng; action trả 3 dạng khác nhau); dữ liệu sai trả 422, không 400 |
| 8 | Render & SEO | Lẻ tẻ | **0 file `loading.tsx`** (đề ghi rõ); web thiếu `global-error.tsx` |
| + | Git, .env.example, secret, mobile | Lẻ tẻ | Không nhánh + PR; không có kiểm tra mobile tự động; Lighthouse mobile dashboard 74–75 |
| Nộp | README, seed, báo cáo, demo | Lẻ tẻ | README không liệt kê tài khoản demo theo vai trò; báo cáo, video chưa có |

## 2. Chi tiết từng nhóm

### 2.1 TypeScript — Triệt để (gần đủ)

| Tiêu chí | Số liệu | Phủ rộng? | Đúng chuẩn? | Ghi chú |
|---|---|---|---|---|
| `strict: true` | `packages/typescript-config/base.json:18`; 7/7 tsconfig kế thừa (`nextjs.json`, `react-library.json` extends `base.json`) | Có | Có | |
| Không `any` | 1 chỗ: `packages/ui/src/components/hairline/filter-bar.tsx:62` | Có | **Chưa đủ**: chỉ có `eslint-disable-next-line`, không ghi lý do. Đề đòi "có chú thích lý do" | Thêm 1 dòng lý do (vendored Hairline, generic phương sai). Nhỏ |
| `@ts-nocheck` | `apps/keycloak-theme/src/kc.gen.tsx:6` (file sinh tự động bởi keycloakify) | — | Chấp nhận được | Nên nêu trong báo cáo |
| Generic tự viết | `apps/dashboard/lib/http.ts:29` `apiFetch<T>`, `features/plan/math.ts:173`, `features/energy/queries.ts:32`, `features/copilot/components/copilot-provider.tsx:115` | Có | Có | |
| Utility type | dashboard 79, auth 17, keycloak-theme 10, web 3 dòng (ui 346, vendored) | Có | Có | |
| Type guard | 6 trong code nhóm: `features/auth/account.ts:18`, `lib/errors.ts:17`, `i18n/client-messages.ts:33`, `features/insight/components/watch-list.tsx:30`, `features/copilot/components/copilot-panel.tsx:68`, `apps/web/components/card-nav.tsx:88` | Có | Có | |
| Kiểu dùng chung giữa tầng | Zod schema → `z.infer` dùng ở `server.ts`, action và UI; `packages/auth` export `Role`, `Permission` cho cả 2 app | Có | Có | Kiểu không chia sẻ với backend Python (chấp nhận được với kiến trúc C) |

### 2.2 Kiến trúc & pattern React — Lẻ tẻ

| Tiêu chí | Số liệu | Phủ rộng? | Đúng chuẩn? | Việc cần |
|---|---|---|---|---|
| Thư mục theo feature | `apps/dashboard/features/` 9 feature (auth, billing, copilot, energy, home, insight, plan, privacy, weather); ESLint cấm import chéo feature (`apps/dashboard/eslint.config.*:14-16`), grep 0 vi phạm | Triệt để | Có | `apps/web` không chia feature (chỉ landing, chấp nhận được) |
| ≥2 custom hook **generic** | Hook do nhóm viết: 12 (`useSidebar`, `useNavLabel`, `useDetailSheet`, `useDictation`, `useCopilot`, `usePanel`, `useWappiState`, `useFormat`, `useMediaQuery`, `useLandingHref`, `useHighlightedCode`, `useIsMobile`). **Không cái nào generic.** 2 hook generic `useShake<T>` (`packages/ui/src/components/hairline/field.tsx:50`) và `useInteractionActivity<T>` (`.../ui-interaction-motion.ts:26`) là code Hairline vendored (`.claude/sdlc.json` chặn sửa thư mục này) | **Chưa có** (phần nhóm viết) | — | Viết 2 hook generic có lý do thật, ví dụ `useActionState`-wrapper `useServerAction<TInput, TResult>` cho các form gọi action, `useReadJson<T>(url)` thay `readJson<T>` trong copilot-provider. **Nhỏ** |
| HOC / Render Props / Compound | Compound: `DetailSheet*` 8 phần chung Context (`apps/dashboard/components/shared/detail-sheet.tsx:69,82,193,209,220,236,252,265,281`), **chỉ 1 nơi dùng** `features/insight/components/add-alert.tsx`. HOC: 0. Render props: 0 | Lẻ tẻ (đạt mức tối thiểu "ít nhất 1") | Có: Context + các phần ghép | Viết lý do chọn trong báo cáo. Nếu muốn chắc điểm: dùng DetailSheet ở thêm 1 chỗ hoặc làm 1 compound có trạng thái (ví dụ bộ lọc). Nhỏ |

### 2.3 State toàn cục — Chưa có

| Tiêu chí | Hiện trạng | Đúng chuẩn? |
|---|---|---|
| Redux Toolkit hoặc Zustand | Không có trong `package.json` nào; không import nào | — |
| Context cho state ít thay đổi | Có: theme (`packages/ui-patterns/src/theme-provider.tsx:4`, next-themes), sidebar (`apps/dashboard/components/layout/sidebar/sidebar.tsx:22`), detail sheet (`components/shared/detail-sheet.tsx:69`) | Đúng |
| Context cho state đổi nhiều | `CopilotContext` (`features/copilot/components/copilot-provider.tsx:90`) giữ danh sách hội thoại và tin nhắn đang stream (cập nhật mỗi sự kiện SSE, dòng 323); `value` là object mới mỗi render (dòng ~360–428) | **Sai mục đích** theo chính đề ("Context cho state ít thay đổi"). `PanelContext` đã được tách và `useMemo` (dòng 343) là đúng |

Repo đã có sẵn quy ước Zustand (`.claude/rules/client-state.md`, `docs/client-state.md`: store factory trong `features/<name>/store.ts`, provider trong `components/`, key theo user id) nhưng **chưa có store nào** — docs mô tả thứ không tồn tại.

Việc tối thiểu: cài `zustand`, chuyển state luồng chat (threads, activeId, consents) của copilot sang `features/copilot/store.ts` theo đúng `docs/client-state.md`, đọc bằng selector; giữ Context cho theme/sidebar. Viết lý do chọn trong báo cáo. **Vừa** (copilot-provider ~430 dòng, có 2 test component mock provider này phải sửa).

### 2.4 Hiệu năng — Lẻ tẻ

| Tiêu chí | Số liệu | Phủ rộng? | Đúng chuẩn? |
|---|---|---|---|
| Code-splitting | `next/dynamic` 3: `features/copilot/components/copilot-panel.tsx:16`, `features/copilot/components/wappi-avatar.tsx:15`, `apps/web/components/landing/wappi-band.tsx:26`; `React.lazy` 1: `apps/keycloak-theme/src/login/KcPage.tsx:15`; import động messages i18n | Có | Đúng: tách đúng phần nặng (nhân vật Wappi, thân panel chat) |
| memo/useMemo/useCallback | 5 chỗ, đều ở `features/copilot/components/copilot-provider.tsx:156,169,191,197,238` + `useMemo` 343. Không bật React Compiler | Lẻ tẻ (1 file) | Hợp lý: `loadThreads`/`loadConsents` nằm trong deps effect, `panel` tách context. Nhưng `value` của `CopilotContext` không memo nên các `useCallback` khác ít tác dụng với consumer |
| Danh sách ≥200 dòng | **Không có danh sách nào chứng minh ≥200 dòng.** `DataTable` phân trang phía client 10 dòng/trang: `features/energy/components/device-list.tsx:140`, `features/copilot/components/widgets.tsx:198`. Cảnh báo cắt cứng `?limit=20` không có nút xem tiếp (`features/insight/server.ts:21`). Không giới hạn, không phân trang: lịch sử hóa đơn (`features/billing/server.ts:21`, render `features/billing/components/past-bills.tsx:66`), tin nhắn chat (`features/copilot/components/copilot-thread.tsx:255`), lịch sử kế hoạch (`features/plan/components/plan-history.tsx:41`) | **Chưa có** đúng nghĩa đề | — |
| Lighthouse/Profiler trước–sau | Chỉ có số "hiện tại" trong `docs/work/2026-11-25-landing-redesign/handoff.md:28-33`: landing mobile vi 85, en 94; dashboard mobile 74–75, desktop 95. Không có cặp trước/sau, không ảnh | **Chưa có** | — |

Việc cần:
- Chọn 1 danh sách có thể lớn thật (lịch sử cảnh báo hoặc nhật ký hoạt động thiết bị), seed ≥200 dòng, phân trang phía server (`limit`/`offset` hoặc cursor qua `searchParams`) hoặc virtualization. **Vừa**, cần backend hỗ trợ tham số trang (kiểm `fastapi:` OpenAPI trước). Cần số liệu chạy thật (ảnh danh sách 200+ dòng).
- Lighthouse trước/sau: đo 1 trang dashboard trước, áp 1 tối ưu (handoff đã chỉ ra: tách chunk client chung của layout — sidebar, Wappi entry, copilot provider), đo lại. **Vừa**, bắt buộc chạy thật.

### 2.5 Kiểm thử — Lẻ tẻ

| Tiêu chí đề | Số liệu | Đạt? |
|---|---|---|
| Jest/Vitest + **React Testing Library** | Vitest 5 ở 5 workspace; **không có RTL**, môi trường `node` ở cả 3 config (`apps/dashboard/vitest.config.ts`, `apps/web/vitest.config.ts`, `packages/auth/vitest.config.ts`) | **Không** |
| ≥15 test | 364 | Có |
| Unit test hàm/reducer | Nhiều: `features/plan/__tests__/math.test.ts` (33), `features/billing/__tests__/forecast.test.ts` (14), `features/copilot/__tests__/schemas.test.ts` (11)… | Có |
| Test component **có tương tác người dùng** | 4 file `.tsx` (`components/shared/__tests__/pending-button.test.tsx`, `button-types.test.tsx`, `features/copilot/__tests__/copilot-panel.test.tsx`, `copilot-thread.test.tsx`) + `app/__tests__/boundaries.test.ts`, đều `renderToStaticMarkup` rồi so chuỗi HTML. 0 `userEvent`/`fireEvent` | **Không** |
| Test bất đồng bộ có mock API | ~21 file mock `../server`, `@/lib/http` hoặc `fetch` (ví dụ `features/plan/__tests__/actions.test.ts`, `features/privacy/__tests__/export.test.ts`, `features/copilot/__tests__/voice.test.ts` stub `fetch`, `app/api/copilot/__tests__/read-routes.test.ts`) | Có |
| Coverage ≥50% thư mục logic chính | Không đo được (thiếu `@vitest/coverage-v8`) | **Không có số** |

Chất lượng mock (đúng chuẩn?): test action mock tầng `server.ts` rồi kiểm action (đúng cách, không mock lại chính đối tượng thử). 2 test component mock luôn `copilot-provider` nên chỉ kiểm markup tĩnh — không chứng minh hành vi.

Phủ theo feature (file test): auth 5, billing 2, copilot 12, energy 7, home 1 (chỉ action, `features/home/queries.ts` không test), insight 9, plan 4, privacy 3, **weather 0**. Ngoài feature: `app/api` 2, `lib` 4, `components` 3, `i18n` 1, `config` 1. `apps/keycloak-theme` 0, `packages/ui-patterns` 0.

Việc cần (**nhỏ–vừa**, cần chạy thật):
1. Thêm `@testing-library/react`, `@testing-library/user-event`, `jsdom` vào `apps/dashboard` devDependencies; `environmentMatchGlobs`/`// @vitest-environment jsdom` cho file `.test.tsx`.
2. Viết 3–5 test component có tương tác, ví dụ form thêm cảnh báo (`add-alert.tsx`), nút `PendingButton`, composer chat (gõ + gửi, mock action).
3. Thêm `@vitest/coverage-v8`, `test.coverage` với `include: ["features/**", "lib/**"]`, `thresholds: { lines: 50 }`; chạy `pnpm --filter dashboard exec vitest run --coverage`, chụp số đưa vào báo cáo.

### 2.6 Xác thực & phân quyền — Lẻ tẻ

| Tiêu chí | Hiện trạng | Phủ rộng? | Đúng chuẩn? |
|---|---|---|---|
| Đăng ký/đăng nhập | Keycloak, `registrationAllowed: true` (`fastapi:keycloak/realm/wattprint-realm.json`), Google + email, theme riêng `apps/keycloak-theme` | Có | Có |
| ≥2 vai trò + ma trận | Backend: owner / member (full, daily) / viewer theo nhà + realm `admin` (ma trận ở `docs/course/web/requirement-map.md:23-38`). Web: `packages/auth/src/permissions.ts:2-17` khai `customer/editor/admin` nhưng **chỉ `account:view` được dùng** trong toàn bộ apps (grep 0 chỗ dùng `admin:access`, `content:manage`, `records:manage`, `settings:manage`, `staff:manage`) | Lẻ tẻ | Ma trận web là code chết; chú thích nói "app_metadata", "RLS" (`permissions.ts:1,11`) — sót từ template Supabase, sai với Keycloak |
| Chặn ở route | `apps/dashboard/proxy.ts` chỉ chuyển hướng khi **chưa đăng nhập** (`PROTECTED_PREFIXES`); không chặn theo vai trò. `/api/*`, `/auth/*`, export được bỏ qua và tự kiểm ở handler | Có (authn) | Không chặn theo vai trò |
| Kiểm lại ở tầng dữ liệu | `requirePermission`/`verifySession` 56 lần (queries/actions mọi feature, route handler); backend trả 403 `home_read_only`, `home_owner_required`, `detail_restricted` | Triệt để | Đúng: kiểm sát dữ liệu (docs/authentication.md). UI ẩn phần chỉ chủ nhà thấy: `features/home/components/home-settings.tsx:49`, `app/[locale]/(dashboard)/(pages)/dashboard/settings/privacy/page.tsx:42`, `.../settings/page.tsx:36,39` |
| Mã lỗi khi chưa đăng nhập ở API | Route handler gọi `requirePermission` → `verifySession` → `redirect()` (`apps/dashboard/lib/dal.ts:43-44`): API trả 307 về `/auth/expired`, **không phải 401 JSON** | — | Lệch đề (đề đòi 401) |

Việc cần: (a) Trong báo cáo, trình bày ma trận theo vai trò nhà (owner/member/viewer) + 2 lớp (proxy + DAL/backend). (b) Sửa chú thích `permissions.ts:1,11`; hoặc bỏ `editor/admin` không dùng, hoặc dùng thật (ví dụ trang `/dashboard/admin/users` cho realm `admin`, chặn ở proxy theo vai trò). (c) Route handler `/api/*` trả `401 {code, detail}` khi hết phiên thay vì redirect. Mỗi việc **nhỏ**; (b) bản có trang admin là **vừa**.

### 2.7 Backend & API — Lẻ tẻ

| Tiêu chí | Hiện trạng | Phủ rộng? | Đúng chuẩn? |
|---|---|---|---|
| Validate đầu vào ở server (Zod / Pydantic) | Server action: 31 hàm; mọi hàm nhận input đều có Zod hoặc guard (bảng 3). Route handler: 9; 3 cái nhận input dùng Zod (`app/api/copilot/chat/route.ts`, `conversations/[id]/route.ts`, `voice/speech/route.ts`), `voice/transcribe/route.ts:16-27` kiểm content-type + kích thước tay (hợp lý cho body nhị phân). Mọi response backend đều `Schema.parse` trong `features/*/server.ts`. Backend: Pydantic | Triệt để | Gần đúng; xem các lệch ở bảng 3 |
| Mã HTTP đúng | Web handler: 204, 413, 422 + chuyển tiếp mã backend (`app/api/copilot/respond.ts` `failure`). Backend: 400/401/403/404/409/422/503 (`fastapi:libs/wattprint_common/wattprint_common/exceptions.py:30-69`) | Có | Dữ liệu vào sai trả **422** chứ không 400 (cả web lẫn FastAPI). Chấp nhận được nếu giải thích; 401 ở web API bị thay bằng redirect (2.6) |
| Định dạng lỗi thống nhất | `AppError` → `{detail, code}` (`exceptions.py:100-103`); web handler `{code, detail}` (`respond.ts`). Nhưng: FastAPI `RequestValidationError` 422 → `{detail: [...]}` (mảng) ở core/account/copilot/notification (chỉ text2sql có handler riêng, `fastapi:services/text2sql/text2sql_service/main.py:60`); 404 route không tồn tại → `{"detail":"Not Found"}` không `code` (`register_exception_handlers` không đăng ký `HTTPException`, `exceptions.py:128-131`). Server action trả 3 dạng: `{ok:false, code}` (`features/plan/actions.ts:11`), `{ok:false, error: <câu đã dịch>}` (`features/privacy/actions.ts:20`), `{error}` (`features/auth/actions.ts:72`) | **Lẻ tẻ** | Thiếu handler chung |

Việc cần: trong `register_exception_handlers` thêm handler cho `RequestValidationError` và `StarletteHTTPException` trả `{detail, code}` (code `validation_error`, `not_found`); giữ chi tiết lỗi trường trong trường phụ `errors`. Thống nhất kiểu kết quả action thành `{ok:true}|{ok:false, code}` và dịch ở client. **Nhỏ–vừa** (backend có test OpenAPI/422 phải cập nhật).

### 2.8 Render & SEO — Lẻ tẻ

| Tiêu chí | Số liệu | Phủ rộng? | Đúng chuẩn? |
|---|---|---|---|
| Chọn CSR/SSR/SSG/ISR + lý do | `cacheComponents: true` cả 2 app; landing tĩnh theo locale (`apps/web/app/[locale]/layout.tsx` `generateStaticParams`); dashboard động trong `<Suspense>` (19 page/layout, 0–9 Suspense mỗi trang); dữ liệu công khai `"use cache"` (`features/auth/queries.ts:10` demo homes, `features/home/queries.ts:41` tỉnh), dữ liệu người dùng `"use cache: private"` (`lib/dal.ts:27`) hoặc `React.cache` | Triệt để | **Đúng**: không có `"use cache"` nào chứa dữ liệu theo người dùng; `params`/`searchParams` được await trong component con trong Suspense (`sign-in/page.tsx:40`, `devices/[id]/page.tsx:51,61`) đúng `.claude/rules/routes.md` |
| `loading.tsx` | **0 file** trong cả 2 app (dashboard 14 trang dữ liệu, web 3 trang) | **Chưa có** | Thay bằng `<Suspense>` trong trang — đúng kỹ thuật nhưng **không khớp chữ của đề** |
| `error.tsx` | dashboard: `app/[locale]/error.tsx`, `app/[locale]/(auth)/error.tsx`, `app/global-error.tsx`; web: `app/[locale]/error.tsx`. Thiếu `apps/web/app/global-error.tsx` | Gần đủ | Có |
| `not-found.tsx` / `forbidden.tsx` | `not-found.tsx` cả 2 app (`[locale]`), catch-all `[...rest]/page.tsx` gọi `notFound()`; `apps/dashboard/app/[locale]/forbidden.tsx` + `experimental.authInterrupts` | Có | Có |
| Metadata API | `generateMetadata` ở **19/19** trang thật (16 dashboard + 3 web) + 2 layout gốc; sign-in đặt `robots: noindex` | Triệt để | Có. Trang chi tiết thiết bị/kế hoạch dùng tiêu đề tĩnh (chấp nhận được: trang riêng tư) |
| sitemap / robots | `apps/web/app/sitemap.ts` (3 trang, hreflang vi/en/x-default), `apps/web/app/robots.ts`, `apps/dashboard/app/robots.ts` (disallow toàn bộ, đúng cho app sau đăng nhập) | Có | Có |
| JSON-LD | `apps/web/app/[locale]/page.tsx` → `components/landing/structured-data.tsx` | Có (chỉ trang cần) | Có |

Việc cần: thêm `loading.tsx` (skeleton có kích thước, theo `.claude/rules/routes.md`) ít nhất ở `apps/dashboard/app/[locale]/(dashboard)/(pages)/`, `(dashboard)/(chat)/`, `(auth)/` và `apps/web/app/[locale]/`; thêm `apps/web/app/global-error.tsx`. **Nhỏ**, nhưng phải chạy lại `test:e2e:instant` vì `loading.tsx` đổi khung điều hướng tức thì khi `partialPrefetching` bật. Ghi bảng render theo trang vào báo cáo (đã có nháp ở `requirement-map.md:51-60`).

### 2.9 Ngoài ra — Lẻ tẻ

| Mục | Hiện trạng | Kết luận |
|---|---|---|
| Git theo tính năng | 132 commit, Conventional Commits (feat 47, fix 40, docs 24, chore 10…), commitlint. 3 tác giả 81/26/25. Chỉ nhánh `main`, 1 merge | Có commit theo tính năng; **không nhánh + PR** (đề "khuyến khích") |
| `.env.example` | `apps/dashboard/.env.example`, `apps/web/.env.example` (tracked). keycloak-theme không cần env | Có |
| Không commit secret | `git ls-files` chỉ có 2 `.env.example`; `.env.local`, `.env` bị `.gitignore` (`apps/dashboard/.gitignore:2`, `.gitignore:42`); `git grep` mẫu SECRET/TOKEN/PASSWORD dài: 0; lịch sử không có commit thêm `.env` | Có |
| Mobile | 132 dòng class responsive (`sm:/md:/lg:`) trong dashboard; quy tắc 375/768/1024/1440 trong `.claude/rules/ui.md`; Playwright chỉ project `Desktop Chrome` (`apps/dashboard/playwright.config.ts`); Lighthouse mobile dashboard 74–75 | Lẻ tẻ: không có bằng chứng tự động; cần ảnh chụp 375 px trong báo cáo. Thêm project `devices["Pixel 7"]` cho smoke e2e: **nhỏ** |

### 2.10 Nộp bài — Lẻ tẻ

| Mục | Hiện trạng | Việc cần |
|---|---|---|
| Tên repo `<MãNhóm>_LTWNC_CuoiKy` | repo là `wattprint-nextjs` | Đổi tên/tạo bản nộp. Nhỏ |
| README cài đặt, chạy | Có (`README.md`) | |
| Tài khoản demo **từng vai trò** | Không liệt kê. README chỉ nói "Xem nhà demo" (`README.md:31`) và "đăng nhập bằng tài khoản đã nạp ở backend" (`README.md:68`). Seed tạo tài khoản role `user` mật khẩu `DEMO_PASSWORD` (`fastapi:services/core/scripts/seed_demo_homes.py:4,330`), admin realm qua `WATTPRINT_ADMIN_PASSWORD` | Thêm bảng: owner / member (full, daily) / viewer (khách demo) / admin realm, username + cách đặt mật khẩu (không ghi mật khẩu thật vào repo nếu là secret prod). Nhỏ |
| Script seed | `fastapi:services/core/scripts/seed_demo_homes.py`, `seed_demo_plans.py`, `setup.sh` | Có; README web nên trỏ tới |
| Báo cáo PDF ≤20 trang | Chỉ có template `docs/course/template/bao-cao-ptit.docx` | Lớn, cần số liệu chạy thật (coverage, Lighthouse, ảnh màn hình, phân công %) |
| Video 5–10 phút, link triển khai | Không trong repo | |

## 3. Bổ sung: kỹ thuật đã áp dụng có áp đủ mọi nơi cần, đúng chuẩn không

Nguồn quy định: đề + `AGENTS.md`, `CLAUDE.md`, `.claude/rules/{routes,dashboard-data,auth,client-state,ui}.md`, `docs/*.md`.

| Kỹ thuật (nguồn) | Nơi cần áp | Phủ rộng? | Đúng chuẩn? | Chưa áp / áp sai |
|---|---|---|---|---|
| Zod validate input ở mọi server action (đề #7, `dashboard-data.md` "authorize → Zod-validate → write") | 31 action trong 6 file `features/*/actions.ts` | Có: mọi action có input đều validate; action không input (`stopPlanAction`, `deleteConversationsAction`, `inviteAction`, `leaveHomeAction`, sign-in) không cần | **Lệch thứ tự và cách báo lỗi**: `setMemberDetailAction`, `removeMemberAction` parse **trước** khi authorize (`features/privacy/actions.ts:98-99,104`, auth nằm trong `change()` dòng 84). `.parse()` ném lỗi → error boundary 500 (`privacy/actions.ts:43,59,98,99,104`) trong khi `plan/actions.ts:16` dùng `safeParse` trả `{ok:false, code:"invalid"}`. `accountAction` dùng `Object.hasOwn` thay Zod (`auth/actions.ts:61`, chấp nhận được) | Sửa thứ tự trong privacy; thống nhất `safeParse` + kết quả. Nhỏ |
| Zod validate input ở route handler | 9 handler; 4 nhận input | Có | `voice/transcribe/route.ts` kiểm tay (hợp lý với body nhị phân). `auth/callback/route.ts` để thư viện OIDC kiểm `code/state` (hợp lý) | — |
| Parse mọi response backend bằng Zod DTO (`dashboard-data.md`) | mọi hàm đọc trong 9 `features/*/server.ts` | **Triệt để** (mọi `apiFetch` trả dữ liệu đều bọc `Schema.parse`; các lệnh ghi trả void) | Có. `privacy/server.ts:100` `apiFetch<unknown>` cho file xuất dữ liệu (đúng: dữ liệu thô người dùng tải về) | — |
| `ApiError` / không biến lỗi thành `[]` (`dashboard-data.md`) | mọi lời gọi backend | Triệt để: chỉ qua `lib/http.ts`; 2 ngoại lệ có ghi lý do (demo homes, watch statuses) | Có. Chú thích `lib/http.ts:79` nói backend trả "RFC 7807 problem details" — sai, backend trả `{detail, code}` | Sửa chú thích. Nhỏ |
| Định dạng lỗi thống nhất | web handler, action, backend | Lẻ tẻ | Xem 2.7: 3 dạng kết quả action, 422/404 FastAPI không có `code` | Xem 2.7 |
| `requirePermission`/DAL sát dữ liệu (`auth.md`, `dashboard-data.md`) | mọi query, action, route handler | Triệt để (56 lời gọi; 9/9 handler; mọi `queries.ts` trừ `auth/queries.ts` vốn là dữ liệu công khai) | Đúng chỗ (không ở layout). Nhưng API handler trả redirect thay 401 (`lib/dal.ts:43`) | 2.6(c) |
| `"use cache"` đúng loại dữ liệu (`AGENTS.md`, docs/data-fetching.md) | dữ liệu công khai vs theo người dùng | Có | **Đúng**: 2 `"use cache"` chỉ cho dữ liệu chung; phiên dùng `"use cache: private"`; dữ liệu người dùng dùng `React.cache` (energy 11, billing 4, plan 4, insight 3, home 2, privacy 1, weather 1) | — |
| `<Suspense>` quanh runtime API, fallback có kích thước (`routes.md`) | mọi trang động | Triệt để (mọi trang dữ liệu có 1–9 Suspense; không await `params/searchParams/cookies` ở đầu page/layout) | Đúng | Không kiểm từng fallback; không thấy `fallback={null}` trong grep nhanh |
| `loading.tsx` / `error.tsx` / `not-found.tsx` mỗi khu (đề #8; đề 5 ghi "cho từng khu") | dashboard: `[locale]`, `(auth)`, `(dashboard)/(pages)`, `(dashboard)/(chat)`; web: `[locale]` | loading **0/5**; error 3/5 (thiếu riêng cho `(pages)`, `(chat)` — chúng dùng chung `[locale]/error.tsx`, chấp nhận được); not-found 2/2 app; web thiếu `global-error.tsx` | error.tsx là Client Component đúng | Xem 2.8 |
| Metadata từng trang | 19 trang | Triệt để | Có | — |
| i18n đủ key vi/en (`docs/internationalization.md`) | dashboard 11 file messages, web 3 | Triệt để: `en.ts` `satisfies typeof vi` (dashboard `messages/en.ts:28`, web `messages/en.ts:8`) nên thiếu key là lỗi biên dịch; ESLint cấm chữ cứng trong JSX; grep 0 chuỗi tiếng Việt cứng trong `.tsx` | Có | — |
| Ranh giới feature + `server-only` (`AGENTS.md`, ESLint) | 9 feature | Triệt để: ESLint cấm import chéo, bắt `import "server-only"` trong `server.ts`/`queries.ts` (9/9 `server.ts` có), cấm barrel | Có; grep 0 import chéo | — |
| Hook generic (đề #2) | dashboard | **Chưa có** (0/12 hook nhóm viết) | — | 2.2 |
| Type guard (đề #1) | chỗ thu hẹp `unknown` | Có ở các chỗ cần (6). Một số chỗ vẫn ép kiểu `as` thay guard: `plan/actions.ts:24`, `privacy/actions.ts:27`, `lib/errors.ts:40` (`error.body as {code?}`) — lặp 3+ lần | Lẻ tẻ | Viết 1 guard/hàm `errorCode(error)` dùng chung. Nhỏ |
| Test cho từng feature (`dashboard-data.md`: logic mới có test trong `features/<name>/__tests__/`) | 9 feature | 8/9 (weather 0); home chỉ test action | Đúng cách mock tầng dưới; component test chỉ markup tĩnh | Thêm test weather, home queries. Nhỏ |
| Zustand theo `docs/client-state.md` | state client dùng chung xa nhau (copilot) | **Chưa có**: docs có, code không | — | 2.3 |
| memo/useCallback "ở chỗ có lý do" (đề #4) | provider/consumer nặng | 1 file | Hợp lý; `CopilotContext` value không memo nên tác dụng hạn chế | Sẽ hết khi chuyển sang Zustand |
| Phân trang/virtualization (đề #4) | danh sách có thể dài: hóa đơn, cảnh báo, chat, lịch sử kế hoạch, thiết bị | 1/5 (DataTable thiết bị, phân trang client) | Cắt cứng `limit=20` ở cảnh báo không phải phân trang | 2.4 |

## 4. Chỗ `requirement-map.md` sai hoặc lỗi thời

| Dòng | Map ghi | Thực tế 2026-12-09 |
|---|---|---|
| 3 | "đề, bản gốc không giữ trong repo" | `docs/course/web/de-bai-web.pdf` có (chưa commit) |
| 13 | "Chỉ có 1 chỗ dùng any, có chú thích tắt lint" → "Có" | Chú thích chỉ là `eslint-disable`, không có lý do như đề đòi; nằm trong code vendored |
| 13 | 72 dòng utility type | dashboard 79, auth 17, keycloak-theme 10, web 3 |
| 14 | Đếm `useShake<T>`, `useInteractionActivity<T>` là hook generic | Là code Hairline vendored, không do nhóm viết; dễ bị hỏi khi bảo vệ. Hook nhóm viết: 0 generic |
| 15 | Context: "Wappi, sidebar, detail sheet" → state ít đổi | Context Wappi giữ luồng chat đổi liên tục: sai mục đích theo đề |
| 16 | Lighthouse mobile "74 đến 77", "nguồn số đo không còn trong repo" | Nguồn có: `docs/work/2026-11-25-landing-redesign/handoff.md:28-33` (landing vi 85, en 94; dashboard 74–75 mobile, 95 desktop) |
| 17 | 310 test / 58 file; web 19, ui 9 | 364 test / 72 file; dashboard 300/56, auth 34/7, web 20/5, ui 10/4 |
| 18 | "Phía web chỉ có một quyền account:view" | Đúng, nhưng không nêu `customer/editor/admin` là code chết và chú thích Supabase sai (`permissions.ts:1,11`); route handler trả redirect chứ không 401 |
| 19 | "Web gói mọi lỗi 4xx thành ApiError" | Gói **mọi** mã không 2xx (`lib/http.ts:75`), cả 5xx, và 503 khi không kết nối được |
| 20 | "Landing chưa có error.tsx"; dashboard "2 file" error | `apps/web/app/[locale]/error.tsx` đã có; dashboard có thêm `global-error.tsx` và `forbidden.tsx` |
| 21 | "106 commit, 2 tác giả (102 và 4)" | 132 commit, 3 tác giả (81, 26, 25) |
| 59 | `/dashboard/*` "14 trang" | 15 trang dữ liệu + copilot (16 page.tsx dưới `(dashboard)`) |
| 70 | README "Có script seed" | Seed nằm ở backend; README web không trỏ tới, không liệt kê tài khoản |

## 5. Việc tối thiểu, xếp theo rủi ro mất điểm

| # | Việc | Nhóm | Cỡ | Cần chạy thật? |
|---|---|---|---|---|
| 1 | Zustand cho state copilot + lý do trong báo cáo | 3 | Vừa | Có (chạy app, test) |
| 2 | RTL + jsdom + 3–5 test tương tác; `@vitest/coverage-v8` + ngưỡng 50%, chụp số | 5 | Nhỏ–vừa | Có |
| 3 | `loading.tsx` cho từng khu + `apps/web/app/global-error.tsx` | 8 | Nhỏ | Có (`test:e2e:instant`) |
| 4 | Danh sách ≥200 dòng có phân trang server hoặc virtualization | 4 | Vừa | Có (seed 200+ dòng, ảnh) |
| 5 | Lighthouse trước/sau 1 tối ưu (tách chunk layout dashboard) | 4 | Vừa | Có |
| 6 | 2 hook generic do nhóm viết, dùng thật | 2 | Nhỏ | Test đơn vị |
| 7 | 401 JSON ở `/api/*`; handler lỗi chung FastAPI (422/404 có `code`); thống nhất kết quả action | 6, 7 | Nhỏ–vừa | Test |
| 8 | Ma trận vai trò: bỏ hoặc dùng `editor/admin`, sửa chú thích Supabase | 6 | Nhỏ (vừa nếu thêm trang admin) | — |
| 9 | README bảng tài khoản demo theo vai trò + trỏ seed | Nộp | Nhỏ | Kiểm đăng nhập từng tài khoản |
| 10 | Lý do `any` tại `filter-bar.tsx:61`; thứ tự authorize→validate ở `privacy/actions.ts:98-104` | 1, 7 | Nhỏ | — |

Không kiểm: chạy `next build`, e2e Playwright, Lighthouse, giao diện 375 px thật; từng fallback Suspense; test backend.
