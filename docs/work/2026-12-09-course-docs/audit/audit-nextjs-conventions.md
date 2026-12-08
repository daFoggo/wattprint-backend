# Audit quy chuẩn wattprint-nextjs

Ngày: 2026-12-09. Phạm vi: `apps/dashboard`, `apps/web`, `apps/keycloak-theme`, `packages/*`. Chỉ đọc, không sửa code.

## 0. Cách kiểm

| Bước | Lệnh / nguồn | Kết quả |
|---|---|---|
| Lint + typecheck + test | `pnpm check` (turbo) | Xanh: 17/17 task, EXIT=0. dashboard 56 file / 300 test, web 20, auth 34, ui 10 |
| Grep có chủ đích | Grep/ripgrep theo từng quy chuẩn ở mục 2 | Đếm vi phạm thật, loại dương tính giả bằng đọc tay |
| Quét spacing/override | script `scan.js` (scratchpad) | Đếm bậc spacing và className đè size |
| Tài liệu đối chiếu | `node_modules/next/dist/docs` (Next 16.4.6), AGENTS.md, CLAUDE.md, REVIEW.md, `.claude/rules/*` (8 thẻ), `docs/*`, skill `next-mono-base`, `design-system`, `features/README.md` | Bản `.agents` và `.claude` của skill khớp nhau (Compare-Object = 0) |

Vì lint xanh, mọi quy chuẩn đã có rule ESLint đều đạt. Báo cáo tập trung vào: quy chuẩn chưa có máy kiểm, lỗ hổng của rule lint, quy chuẩn tự mâu thuẫn và quy chuẩn không hợp lý.

Mức vi phạm:
- **Sai chuẩn**: có quy chuẩn, code làm ngược.
- **Thiếu**: chỗ cần áp dụng mà chưa áp dụng (hoặc quy chuẩn thiếu một trường hợp có thật).
- **Thừa**: áp dụng/ghi chép không cần thiết, over-engineering, hoặc quy tắc phi thực tế.

## 1. Bảng quy chuẩn (2 cột)

| # | Quy chuẩn (nguồn) | Phủ rộng? | Đúng chuẩn, hợp lý? |
|---|---|---|---|
| 1 | Ranh giới feature: không import chéo `@/features/*` (eslint, monorepo rule) | Có, lint xanh | Rule chỉ chặn alias. Import tương đối lọt: `features/energy/__tests__/confidence.test.ts:3-4` → `../../billing/forecast`, `../../billing/schemas` |
| 2 | `server.ts` chỉ fetch backend, không đọc headers/secret (project-structure) | Gần đủ | Sai: `features/auth/server.ts:3` import `headers` từ `next/headers`; `:5` import `demoGuestSecret` từ `@/lib/dal`. Quy chuẩn tự kẹt: chỉ DAL/env được đọc secret, feature không được import `lib/env` → server.ts không có đường hợp lệ |
| 3 | Mọi read qua `queries.ts` có `requirePermission` | Có: mọi queries.ts gọi `requirePermission("account:view")` | Hợp lý. Copilot không có queries.ts, đọc qua route handler (xem #12) |
| 4 | Action: authorize → Zod → write → updateTag → redirect (rule dashboard-data, adding-a-feature, skill mutations.md) | Authorize có ở mọi action trừ `startDemoAction` (public, cố ý) và `signOutAction` | Sai thứ tự: `privacy/actions.ts:94-110` (setMemberDetail, removeMember, leaveHome) `.parse` trước auth. Dùng `.parse` ném lỗi thay vì `safeParse` trả giá trị: copilot/actions.ts:32,33,49,50,60,61; privacy:43,59,98,99,104; insight:103,112 |
| 5 | Invalidate sau mutation | Có `refresh()` ở home, insight, plan, privacy, auth viewDemoHome; `updateTag(SESSION_TAG)` chỉ ở auth | Code theo data-fetching §5.2 (`refresh()`), docs khác nói `updateTag`. Thiếu: copilot actions và `insight acknowledgeAlertAction` không refresh |
| 6 | Cache: queries dùng `"use cache: private"` + cacheTag (adding-a-feature b3, skill, project-structure) | Không: chỉ 3 chỗ "use cache": `features/auth/queries.ts:10`, `features/home/queries.ts:41`, `lib/dal.ts:27` (private) | Code đúng theo data-fetching §5.2 + rule card (React.cache, đọc tươi). Docs còn lại lỗi thời → xem §3 |
| 7 | Không nuốt lỗi bằng catch-all (dashboard-data rule, 2 ngoại lệ) | Gần đủ | Sai: `app/.../dashboard/page.tsx:92` `getWatches().catch(() => null)`; `_components/crumbs.tsx:30` `recordName().catch(() => ({}))`. Thiếu tài liệu: ~17 chỗ map 404→null qua `missingHome`/`isNoHome` (rethrow lỗi khác, hợp lý nhưng rule card chưa ghi): billing/queries 21,33-34,46,58; energy 33,52,216,244; home 14; insight 16,26,35; plan 13,22,35,44; privacy 37,43 |
| 8 | Page không import `lib/auth` trực tiếp | Gần đủ | Sai: `settings/account/page.tsx:30` `getAuthProvider` từ `@/lib/auth` |
| 9 | Guard component `requirePermission` + `fallback={null}` trong page | 3 page: dashboard/page.tsx:55, bill:26, copilot:14; 9 page khác dựa vào queries | Thừa/không nhất quán: queries đã authorize. `forbidden()` trong Suspense đã stream trả 200 |
| 10 | Không await params/searchParams/cookies ở top-level page (data-fetching §4.4) | Có: sign-in:40, devices/[id], crumbs await bên trong con | Đúng. `(dashboard)/layout.tsx:42` await `getMessages()` ở top, không phải runtime data, chấp nhận |
| 11 | Đồng hồ/timezone: không đọc giờ trong render, dùng `Session.calendar.timezone` | Không | Sai: `features/privacy/components/erase-history.tsx:29` `Date.now()+7h` trong useState initializer. Hardcode `"Asia/Ho_Chi_Minh"` 15 chỗ: bill-forecast:66, bill-overview:50, device-forecast:42,47, copilot/chart.ts:50,88,95, widgets:95,100,362, alert-list:64, watch-list:62, plan-data.ts:67,74, weather-card:48. Offset `+7*3_600_000`: plan-progress.tsx:437, plan/math.ts:118, erase-history:29. Trùng `timeZone` đã đặt ở `i18n/request.ts:25` |
| 12 | Server-first, không client fetch (performance-optimization §1.1 cho phép ngoại lệ copilot) | Chỉ copilot: copilot-provider.tsx:116,278,398; copilot/voice.ts:31 | Đúng theo ngoại lệ đã ghi. Route handler (7 file: chat, consents, conversations, conversations/[id] ×2, voice speech, transcribe) import `features/*/server` trực tiếp + `connection()`. `connection()` trong route handler là đúng; docs "prefer io()" không áp cho route handler |
| 13 | Client state: không mirror server data vào store toàn cục; Zustand khi cần | Zustand chưa cài | CopilotProvider (~400 dòng, 8+ useState, giữ threads/consents) gắn ở dashboard layout, không key theo user: thực chất là store toàn cục mirror server data, trái anti-pattern của client-state.md |
| 14 | Form: `useActionState` / `useOptimistic` / `next/form` (docs + skill) | 0 chỗ | Thiếu so với docs. Thực tế gọi action qua `useTransition` với tham số typed, không FormData. Hợp lý cho UI dạng toggle; docs nên ghi đây là mẫu chuẩn |
| 15 | Component nhận action qua prop (adding-a-feature) vs được import actions.ts (project-structure) | 5 component import trực tiếp: copilot-provider, plan-builder, plan-progress, erase-history, members | Hai docs mâu thuẫn, cả hai cách đều đang dùng |
| 16 | Anatomy feature: components/, queries, actions, server, schemas | 23 file helper ngoài anatomy (billing/forecast.ts, energy/days.ts, plan/math.ts, copilot/stream.ts...), đều pure | Hợp lý, docs nên thêm "helper thuần". Sai: `features/plan/components/plan-data.ts` không phải component, lại được `app/_components/crumbs.tsx:6` import |
| 17 | File riêng của route nằm trong `_components` (routing §3.1) | Gần đủ | Sai: `settings/account/delete-account-row.tsx`, `settings/notifications/notification-settings.tsx`. `app/api/copilot/respond.ts` là file không-route trong app |
| 18 | Component chỉ một page dùng → `_components` (§3.1) | Không: ~37 feature component chỉ 1 page dùng | Thừa/phi thực tế: mâu thuẫn với feature route-agnostic. Nên bỏ quy tắc hoặc giới hạn cho component không chứa logic feature |
| 19 | `components/shared` = dùng ≥2 nơi | Một phần | chart-key (energy), detail-sheet (insight), icon-link (energy) chỉ 1 feature dùng |
| 20 | Test: mỗi feature có test; mỗi route 1 smoke e2e | Một phần | Thiếu: weather 0 test; e2e chỉ smoke.spec (redirect chưa đăng nhập, thiếu /dashboard/alerts) và copilot-history |
| 21 | Hairline trước, shadcn fallback; sheet dùng Hairline (skill design-system, hairline-ui) | Phần lớn | Rule card `ui.md` cho phép shadcn ở breadcrumb và detail sheet, nhưng skill design-system đòi Hairline sheet: hai nguồn mâu thuẫn. Sai theo cả hai: `detail-sheet.tsx:8` shadcn Button cho SheetClose; `add-alert.tsx:24` shadcn sheet (không phải detail sheet). svgs (Google icon) ở dashboard và keycloak-theme |
| 22 | Không đè size component (text-*, h-*) | Gần đủ | Sai: `dashboard-breadcrumb.tsx:41` `<BreadcrumbList className="... text-sm">`. Xám: NumberRoll `text-3xl` (plan-builder:271), StreamingText `text-base` (copilot-message:229), là component kế thừa font nên chấp nhận được |
| 23 | Không dùng raw element khi có component | Gần đủ | Raw `<button>`: crumb-menu:23, nav-tree:170, sidebar:119, demo-home-menu:42, weather-card (trigger). Raw `<table>`: past-bills:55, tier-ladder:36 (không có Table trong Hairline, chấp nhận). `<dialog>`: responsive-dialog:11 (primitive, đúng chỗ) |
| 24 | Không inline style/hex/`<img>` | Có | 26 `style={{}}`, phần lớn width động theo dữ liệu + global-error (đã ghi). 0 hex, 0 `<img>`, 0 useContext, 0 forwardRef |
| 25 | Thang spacing 7 bậc (gap-1.5/2, 3/3.5, 5, 8, 14, pt-20, mt-28) | Không | Thừa/không hợp: thang lấy từ layout blog (rail, TOC, prose). Đếm thực tế: gap/space-4 = 106, 3 = 135, 2 = 126, 1 = 60, 6 = 22; 3.5 = 1, 14 = 1, 28 = 1. Code dùng thang dashboard riêng |
| 26 | Token: chỉ token shadcn gốc (design-system.md §1) | Không | §2 lại định nghĩa brand-field, `--lp-stage`; globals.css có 5 biến oklch/lp tự thêm. Tự mâu thuẫn |
| 27 | i18n: không chuỗi cứng, key vi/en đồng bộ | Có: dashboard 1044 key, web 211, khớp tuyệt đối; `routing.ts` được verify so sánh | Đúng. keycloak-theme dùng i18n của keycloakify, subtitle cứng trong `i18n.ts` (cơ chế riêng, chấp nhận) |
| 28 | Scope messages cho client (pickMessages) | Dashboard có (ROOT/DASHBOARD_CLIENT_NAMESPACES) | Thiếu: `apps/web/app/[locale]/layout.tsx:50` `<NextIntlClientProvider>` không truyền messages → gửi toàn catalog |
| 29 | error.tsx dùng prop `retry` (Next 16.4) | Có | Đúng docs 16.4 |
| 30 | eslint-disable có lý do | Có: 6 chỗ trong app code, đều có lý do | Đúng |
| 31 | `cacheLife` bắt buộc cạnh "use cache" (lint) | Có | Rule chỉ khớp directive cấp hàm; directive cấp file lọt |
| 32 | ui-patterns chỉ chứa thứ ≥2 app dùng | Có: wappi (web + dashboard), link-button (keycloak-theme) | Đúng. packages/ui vendor React Bits chỉ ghi cho CardNav landing |

Tổng: **32 quy chuẩn** được kiểm.

## 2. Vi phạm theo mức

### Sai chuẩn (≈37 chỗ, 12 nhóm)

| Nhóm | Số chỗ | Vị trí |
|---|---|---|
| server.ts đọc headers/secret | 2 | `features/auth/server.ts:3,5` |
| Import chéo feature qua đường tương đối | 2 | `features/energy/__tests__/confidence.test.ts:3-4` |
| Zod trước auth | 3 | `features/privacy/actions.ts:94-110` |
| Catch-all nuốt lỗi | 2 | `dashboard/page.tsx:92`, `_components/crumbs.tsx:30` |
| Hardcode timezone/offset | 18 | 15 chuỗi `Asia/Ho_Chi_Minh` + 3 `+7h` (mục 1 #11) |
| `Date.now()` trong render | 1 | `erase-history.tsx:29` |
| Đè size component | 1 | `dashboard-breadcrumb.tsx:41` |
| Page import `lib/auth` | 1 | `settings/account/page.tsx:30` |
| shadcn thay Hairline | 2 | `detail-sheet.tsx:8` (Button), `add-alert.tsx:24` (sheet) |
| Raw `<button>` | 5 | crumb-menu:23, nav-tree:170, sidebar:119, demo-home-menu:42, weather-card |
| File route ngoài `_components` | 2 | delete-account-row.tsx, notification-settings.tsx |
| File không-component trong components/ | 1 | `features/plan/components/plan-data.ts` |

### Thiếu (9)

| Mục | Vị trí |
|---|---|
| Rule ESLint chặn import tương đối chéo feature và `app/**` import `features/*/server` | `apps/dashboard/eslint.config.js` |
| Ngoại lệ 404→null chưa có trong rule card (~17 chỗ đang dùng) | `.claude/rules/dashboard-data.md` |
| Refresh sau mutation | copilot/actions.ts, insight `acknowledgeAlertAction` |
| Test weather | `features/weather` (0 test) |
| Smoke e2e /dashboard/alerts và các route khác | `e2e/smoke.spec.ts` |
| useActionState/useOptimistic (theo docs) | toàn dashboard: 0 |
| global-error.tsx ở web | `apps/web/app` |
| Scope messages ở web | `apps/web/app/[locale]/layout.tsx:50` |
| `poweredByHeader: false` ở dashboard | `apps/dashboard/next.config.ts` (web có) |

### Thừa (8)

| Mục | Lý do |
|---|---|
| Guard `requirePermission` trong 3 page | queries đã authorize; không đồng đều với 9 page còn lại |
| client-state.md ~380 dòng cho Zustand chưa cài | Tài liệu cho thư viện không dùng |
| Checklist performance (useLayoutEffect cleanup dropdown, inline-script ngày, `priority` ảnh) | Không áp dụng ở đâu, xung đột với i18n doc |
| Thang spacing 7 bậc kiểu blog | Không khớp dashboard |
| Tham chiếu Redis CacheHandler / shared Redis | Không cấu hình; link advanced-patterns §2 sai (§2 là uploads) |
| CopilotProvider mirror server data | Context toàn cục giữ threads/consents |
| Quy tắc §3.1 "1 page dùng → `_components`" (~37 component trái) | Phi thực tế với feature route-agnostic |
| CSP + alias ajv lặp ở 2 next.config | Nên dồn về package config chung |

## 3. Quy chuẩn tự mâu thuẫn và docs lỗi thời

| # | Mâu thuẫn | Nguồn A | Nguồn B | Code theo |
|---|---|---|---|---|
| 1 | Cache per-user | data-fetching §5.2, rule card: React.cache, đọc tươi | adding-a-feature b3, skill next-mono-base, project-structure hàng queries.ts: "use cache: private" + cacheTag | A |
| 2 | Invalidate | data-fetching §5.2: `refresh()` | rule card dashboard-data, adding-a-feature, skill mutations.md: `updateTag` | A |
| 3 | Secret trong server.ts | project-structure: server.ts không đọc headers/secret | "chỉ DAL/env đọc secret" + "feature không import lib/env" | Không có cách hợp lệ |
| 4 | Action vào component | adding-a-feature: qua prop | project-structure: được import actions.ts | Cả hai |
| 5 | Header | skill design-system: "Header = SidebarTrigger + breadcrumb + ThemeToggle" | cùng skill: "theme chọn ở account panel, không nút header" | B |
| 6 | Breakpoint | "burger dưới xl" | "chỉ lg đổi cấu trúc" | không rõ |
| 7 | Số liệu | skill: "metrics là hàng dl, không stat card" | ui.md: "con số chính có hình thức trực quan" | cả hai |
| 8 | Token | design-system.md §1: chỉ token shadcn | §2: brand-field, `--lp-stage` | B |
| 9 | Vị trí Zustand provider | skill: "trong feature layout" | client-state.md: "gắn trong app/" | chưa dùng |
| 10 | Await params | routing-and-layouts §4.2, §5.2 ví dụ await ở top | TIP của chính nó + data-fetching §4.4 | B |
| 12 | Sheet | rule card ui.md: shadcn được cho detail sheet | skill design-system: sheet dùng Hairline | A |
| 11 | Ai làm I/O backend | golden rule 5: chỉ server.ts và lib/dal.ts | lib/http, route handler cũng làm | thực tế rộng hơn |

Docs lỗi thời:

| Chỗ | Lỗi |
|---|---|
| `features/README.md` | Còn `signInWithKeycloakAction` (đã đổi) |
| skill next-mono-base | Ghi Next 16.4.2, cài 16.4.6 |
| skill → `authentication.md#2-architecture` | Anchor gãy (mục thật là "Where things are") |
| skill references/caching.md → advanced-patterns §2 | Trỏ "Redis CacheHandler", §2 thực là uploads |
| project-structure hàng queries.ts | Ghi verifySession + "use cache"; code dùng requirePermission + React.cache |
| routing-and-layouts §7.4 | Ví dụ opengraph cho dashboard chỉ dành cho người đăng nhập |
| advanced-patterns | Nhắc instant.spec.ts, file không tồn tại |

## 4. Xung đột stack vs kiến trúc (chủ dự án quyết)

| # | Xung đột | Hiện trạng | Phương án (để chủ dự án chọn) |
|---|---|---|---|
| 1 | `"use cache: private"` vs đọc tươi | Đọc session bằng private cache từng treo (getOverview); code chuyển sang React.cache + `refresh()` | (a) Chốt "đọc tươi + refresh()", sửa 4 docs còn lại; (b) Quay lại private cache + updateTag khi Next sửa lỗi, ghi debt |
| 2 | Fetch lỗi trong "use cache" làm hỏng prerender | `features/auth/queries.ts:10` phải `await io()` trước, mất static shell của trang sign-in | (a) Giữ, ghi rõ trong debt; (b) Bắt lỗi trong scope cache, trả rỗng với cacheLife ngắn |
| 3 | Refresh token trong `proxy.ts` | Doc Next (`16-proxy.md:31`) nói proxy không dành cho fetch chậm / quản lý session; bị ép vì RSC không set cookie | (a) Chấp nhận, ghi lý do trong authentication.md; (b) Chuyển refresh sang route handler + redirect |
| 4 | `forbidden()`/`notFound()` trong Suspense trả 200 | Guard pattern trong 3 page | (a) Gọi authorize trước Suspense (mất streaming sớm); (b) Bỏ Guard, chấp nhận 200 + UI lỗi |
| 5 | Server Action tuần tự vs đọc phía client | Copilot đọc qua route handler + client fetch, trái "server-first" | (a) Giữ ngoại lệ copilot, thêm `queries.ts` cho read dùng chung; (b) Chuyển read sang RSC + props |
| 6 | Đồng hồ/timezone khi hydrate | `Date.now()` trong client render; VN hardcode vs `session.calendar.timezone` | (a) Một helper `homeTz()` lấy từ session/i18n; (b) Chốt VN-only, ghi rõ, bỏ `calendar.timezone` khỏi docs |
| 7 | Root params `locale()` + scope messages | Dashboard scope, web không | Chọn một chuẩn cho cả 2 app |
| 8 | `connection()` vs "prefer io()" | Route handler dùng `connection()` | Ghi rõ: io() cho RSC, connection() cho route handler |
| 9 | State giữ qua Activity vs CopilotProvider không key theo user | Đổi user có thể thấy thread cũ đến khi reload | (a) `key={userId}` trên provider; (b) Tách server data khỏi context |
| 10 | CSP không nonce | PPR không tương thích nonce (đã ghi trong next.config) | Chấp nhận `'unsafe-inline'` hay bỏ PPR cho trang nhạy cảm |

## 5. Nhất quán dashboard / web / packages

| Khía cạnh | Dashboard | Web | keycloak-theme / packages |
|---|---|---|---|
| global-error.tsx | Có | Không | — |
| poweredByHeader:false | Không | Có | — |
| CSP + alias ajv | Có (bản riêng) | Có (bản lặp) | — |
| Boundary ESLint | Có | Không (không có features/, hợp lý) | keycloak-theme có designSyntaxRule, không có rule text |
| Scope messages client | Có | Không | keycloakify i18n riêng |
| shadcn svgs | Google icon | — | Google icon |
| ui-patterns | wappi | wappi | link-button |

## 6. Chưa kiểm

- `next build` và hành vi runtime (status code thật, hydration).
- design-system §6-10 đọc lướt; advanced-patterns chỉ grep.
- Không đối chiếu từng rule của vercel-react-best-practices.
