# Thẩm định "xung đột stack vs kiến trúc" (Web + Mobile) và toàn bộ phát hiện BE

Ngày 2026-12-09. Chỉ đọc. Không sửa repo, không chạy app/build/test.
Nguồn: `audit-nextjs-conventions.md` §4, `audit-expo-conventions.md` §4, docs repo (kể cả `docs/work/**`), docs Next 16.4.6 đóng gói
(`apps/dashboard/node_modules/next/dist/docs/01-app/`, viết tắt `NEXT/`), và vài trang chính thức đã fetch thật.

Quy ước cột "Link docs": chỉ ghi URL đã fetch. Hai trang Next đã fetch (io, preserving-ui-state) trùng nội dung bản đóng gói; trang Next khác
chỉ ghi đường dẫn bản đóng gói và "URL công khai: chưa xác nhận".

## 0. Tổng kết

| Kết luận | Số | Điểm |
|---|---|---|
| Đã có lý do chính đáng, chỉ sửa docs | 12 | W1, W2, W3, W4, W5, W8, W10, W11, M1, M2, M3, M5 |
| Code cần đổi (đều nhỏ) | 4 | W7, W9, M4, M7 |
| Cần chủ dự án quyết | 3 | W6, M6, M8 |

Đề xuất ban đầu của orchestrator có thể sai ở: W4 (forbidden() không bao giờ chạy), W2 phương án (b) (không hơn io()), W7 "root params"
(không có xung đột), W9 phương án (a) (cần đọc session trong layout; có cách rẻ hơn), W10 "dồn CSP" (hai CSP khác nhau có chủ ý),
M3 (phương án c đã là quy tắc có sẵn), M4 "đổi tài khoản" (đã xử lý), M6 "4 useMemo thừa" (React khuyên giữ). Chi tiết ở từng mục.

## 1. Web (wattprint-nextjs)

### W1. Cache dữ liệu theo người dùng: đọc tươi + refresh() vs "use cache: private" + updateTag

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/data-fetching.md:32` "It is not "use cache: private", because its session check ... hung until the use-cache timeout". `:215-219` FastAPI nhận cập nhật từ meter, job nền, thành viên khác "without a dashboard action"; "A retained resource cache requires invalidation for every writer". `:221` giữ `getOverview` tươi. `.claude/rules/dashboard-data.md:18` "Per-user data stays fresh: `React.cache`". `docs/authentication.md:31-33` cùng ý. Docs còn lỗi thời: `docs/adding-a-feature.md:16,77`, `docs/project-structure.md:76,91`, skill `next-mono-base/SKILL.md:27-28`, `references/caching.md:11`, `references/mutations.md:10`, rule card `dashboard-data.md:17` ("→ `updateTag`"). |
| (2) Docs chính thức | `NEXT/03-api-reference/01-directives/use-cache-private.md:14-16`: production không giữ trên server qua request, chỉ dedupe trong một request và cache trình duyệt theo `stale`. Nghĩa là lợi ích chính chỉ là App Shell/prefetch, không giảm tải backend. Nguyên nhân treo: chưa kiểm được ở upstream. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Chốt "đọc tươi + `React.cache` + `refresh()`"; sửa 7 chỗ docs/skill/rule ở trên. Dữ liệu đổi từ ngoài dashboard (meter, thành viên khác), nên cache phía trình duyệt dễ hiện số cũ; `refresh()` đủ cho mọi action hiện có. |
| (5) Giải thích | Cách A (đang dùng): mỗi lần mở trang hỏi lại máy chủ, số luôn mới, trang hiện chậm hơn một chút. Cách B: nhớ kết quả vài phút trong trình duyệt, mở trang nhanh hơn nhưng có thể thấy số cũ và từng bị treo. Hệ quả chọn A: chỉ cần sửa tài liệu cho khớp. |

Link docs: `NEXT/03-api-reference/01-directives/use-cache-private.md` (URL công khai: chưa xác nhận).

### W2. `await io()` trước fetch có cache (getDemoHomes) làm mất static shell

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `apps/dashboard/features/auth/queries.ts:20-22` "a failed fetch inside a cache scope fails the whole prerender, caught or not (no backend at build in CI)". `docs/work/2026-11-24-ci-build-no-backend/spec.md:12-14` sửa CI đỏ; `:21` tự ghi hệ quả "Sign-in no longer bakes the demo list into the static shell". `docs/work/2026-11-24-demo-flow/spec.md:20-21` lý do `io()` trong `apiResponse`. |
| (2) Docs chính thức | `NEXT/03-api-reference/04-functions/io.md:8,87,103`: `io()` dừng prerender, phần sau chạy lúc request; trong scope cache thì no-op. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs (ghi vào `docs/debt.md` như trade-off đã chấp nhận). Chắc chắn: cao. |
| (4) Nên chọn | Giữ `io()`. Phương án (b) của audit "bắt lỗi trong scope cache, trả rỗng với cacheLife ngắn" không hơn: `expire` < 5 phút thì bị loại khỏi prerender (`docs/data-fetching.md:204`), tức là vẫn không vào shell; còn cacheLife dài thì nướng `[]` vào bản build CI không có backend, nút demo mất tới lần revalidate. Mất mát thực tế chỉ là nút demo hiện chậm một nhịp, danh sách vẫn lấy từ cache 1 giờ. |
| (5) Giải thích | Cách A (đang dùng): danh sách nhà demo tải khi người dùng mở trang, nút hiện trễ một chút. Cách B: nướng sẵn vào trang lúc build, nhưng build trên CI không có máy chủ nên sẽ nướng ra danh sách rỗng. Hệ quả chọn A: không phải sửa code. |

Link docs: https://nextjs.org/docs/app/api-reference/functions/io (đã fetch).

### W3. Refresh token trong `proxy.ts`

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/authentication.md:28` "Tokens are refreshed in `proxy.ts` only: Server Components cannot write cookies." `.claude/rules/auth.md` dòng "Tokens are refreshed in `proxy.ts` only". `docs/data-fetching.md:354-355` proxy chạy cả `/api/` để handler có token mới. Code `packages/auth/src/keycloak/proxy.ts:43` chỉ refresh khi token còn < 60 s; `:112-126` lỗi mạng không đăng xuất mọi người. |
| (2) Docs chính thức | `NEXT/01-getting-started/16-proxy.md:31` "not intended for slow data fetching ... should not be used as a full session management or authorization solution". `NEXT/02-guides/authentication.md:718-773` chính Next minh họa `updateSession` gia hạn cookie và gợi ý refresh token. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Giữ. Proxy ở đây không "quản lý phiên" theo nghĩa doc Next cấm: phân quyền vẫn ở DAL (`lib/dal.ts:40-56`), proxy chỉ chuyển hướng lạc quan. Lời gọi mạng chỉ xảy ra khoảng một lần mỗi vòng đời access token (~5 phút). Phương án route handler + redirect thêm một vòng chuyển hướng và không áp được cho prefetch/RSC. Thêm vào `authentication.md` một câu dẫn `16-proxy.md:31` và giải thích vì sao vẫn chọn proxy. |
| (5) Giải thích | Cách A (đang dùng): cổng vào gia hạn vé đăng nhập khi vé sắp hết, khoảng 5 phút một lần. Cách B: chuyển việc gia hạn sang một trang riêng rồi quay lại, mỗi lần hết hạn người dùng bị nháy trang. Hệ quả chọn A: chỉ thêm một câu giải thích vào tài liệu. |

Link docs: `NEXT/01-getting-started/16-proxy.md`, `NEXT/02-guides/authentication.md` (URL công khai: chưa xác nhận).

### W4. `forbidden()`/`notFound()` trong Suspense đã stream trả 200 (Guard ở 3 page)

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/authentication.md:57` "the app checks only `account:view`, which every role has". `packages/auth/src/permissions.ts:14-16` customer, editor, admin đều có `account:view`. `docs/routing-and-layouts.md:329` chấp nhận "status 200, because the shell has already streamed". `docs/data-fetching.md:161-162` cùng ý. `apps/dashboard/proxy.ts:72-74` người chưa đăng nhập bị chuyển hướng 3xx thật trước khi render. |
| (2) Docs chính thức | `NEXT/03-api-reference/04-functions/forbidden.md`; hành vi status khi đã stream ghi ở `docs/data-fetching.md:161` theo `NEXT/02-guides/streaming.md` (chưa đọc lại từng dòng). |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Không làm gì với status: `forbidden()` không thể chạy vì mọi vai trò có `account:view`; chưa đăng nhập thì proxy đã trả 3xx. Guard ở `copilot/page.tsx:14` có ích thật (trang chỉ có client component, đó là chỗ kiểm phía server duy nhất). Guard ở `dashboard/page.tsx:55` và `bill/page.tsx:26` thừa vì query đã kiểm, xóa hay giữ đều được (vô hại). Ghi một dòng vào `routing-and-layouts.md` về lý do Guard copilot. |
| (5) Giải thích | Cách A: để nguyên, vì tình huống "bị cấm vào" hiện không bao giờ xảy ra và người chưa đăng nhập đã bị đẩy ra từ cổng. Cách B: dời kiểm tra lên trước phần tải dần, trang mất khả năng hiện từng phần sớm mà không được gì thêm. Hệ quả chọn A: không đổi code. |

### W5. Copilot đọc dữ liệu từ client qua Route Handler

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/performance-optimization.md:45` "use authenticated GET Route Handlers rather than Server Actions (which serialize one-at-a-time ...) or eager `DashboardLayout` server fetches (which would run on every signed-in page even when Wappi stays closed)". `app/api/copilot/consents/route.ts:8-11` cùng lý do. Mâu thuẫn còn lại: `docs/data-fetching.md:65,350-351` "never for this app's own UI reads". |
| (2) Docs chính thức | `NEXT/02-guides/backend-for-frontend.md` (được `data-fetching.md:90-91` trích); chat stream là trường hợp client-side hợp lệ. Chưa đọc lại toàn trang. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Giữ. Thêm vào `data-fetching.md` §7.4 một ngoại lệ có tên: "Wappi đọc theo yêu cầu khi mở panel, xem performance-optimization.md §1.1". Không cần thêm `queries.ts`. |
| (5) Giải thích | Cách A (đang dùng): trợ lý chỉ tải lịch sử chat khi người dùng mở nó. Cách B: tải sẵn ở mọi trang, kể cả khi không ai mở trợ lý, tốn thời gian mỗi lần chuyển trang. Hệ quả chọn A: chỉ sửa một câu trong tài liệu. |

### W6. Timezone: hardcode Asia/Ho_Chi_Minh/+7 vs `session.calendar.timezone`; `Date.now()` trong render client

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Có lý do trong code, không trong docs: `apps/dashboard/i18n/request.ts:24` "Homes are in Vietnam: one zone keeps server and browser dates identical (no hydration mismatch)." `features/privacy/components/erase-history.tsx:27` "Today in Vietnam". Ngược lại docs nói lấy từ token: `docs/data-fetching.md:107-108`, `docs/providers.md:28`, `docs/performance-optimization.md:291` (`getCalendar()` không tồn tại trong code; grep 0 kết quả). `docs/design-system.md:349` LogStream nhận `timeZone` "of the home". |
| (2) Docs chính thức | `io()` cho client: `NEXT/03-api-reference/04-functions/io.md:56-66` dùng `use(io())` trước `Date.now()` trong client component. |
| (3) Kết luận | Cần chủ dự án quyết. Chắc chắn: vừa. |
| (4) Nên chọn | Chốt "chỉ Việt Nam": gom 18 chỗ về một hằng (ví dụ `HOME_TZ` cạnh `i18n/request.ts`) hoặc dùng `useTimeZone()`/`getTimeZone()` của next-intl đã cấu hình; xóa `getCalendar()` và `session.calendar.timezone` khỏi 3 docs. Lý do: sản phẩm và dữ liệu là nhà ở Việt Nam, một múi giờ loại bỏ lệch hydrate. `erase-history.tsx:29` chỉ sai lúc nửa đêm và là input ngày, mức thấp: sửa khi gom hằng. Nếu sau này có nhà ngoài VN, khi đó mới đọc từ token. |
| (5) Giải thích | Cách A: chốt cả app dùng giờ Việt Nam, sửa tài liệu và gom về một chỗ, việc nhỏ. Cách B: mỗi nhà một múi giờ lấy từ tài khoản, đúng cho nhà ở nước ngoài nhưng phải sửa khoảng 18 chỗ và lo lệch giờ khi trang tải. Hệ quả: A rẻ và đủ cho hiện tại; B chỉ cần khi có khách ngoài VN. |

### W7. Chỉ gửi phần messages cần cho client; root params `locale()`

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/internationalization.md:25` quy tắc scope chỉ ghi cho `apps/dashboard`; `AGENTS.md` nói docs là nguồn cho dashboard, web "only the landing page". Root params: `docs/internationalization.md:4,15`, cả hai app dùng `locale()` (`apps/web/app/[locale]/layout.tsx:4,22,41`, `apps/web/i18n/request.ts:14`, `apps/dashboard/i18n/request.ts:14`). |
| (2) Docs chính thức | next-intl `NextIntlClientProvider` nhận `messages` (chưa fetch docs next-intl, chưa xác nhận URL). |
| (3) Kết luận | Code cần đổi (nhỏ) cho phần messages; phần root params không có xung đột. Chắc chắn: cao. |
| (4) Nên chọn | `apps/web/app/[locale]/layout.tsx:50`: truyền `messages` chỉ gồm `common` và `landing`. Client component của web chỉ dùng `landing.*` và `common` (`error.tsx:19`, `wappi-band.tsx:57`, `locale-switch.tsx:25`); `legal` (vi 18 KB, en 15 KB) đang bị gửi xuống mọi trang. Không cần thêm test như dashboard. |
| (5) Giải thích | Cách A: trang chủ chỉ gửi xuống trình duyệt phần chữ nó cần, nhẹ hơn khoảng 18 KB mỗi trang. Cách B: để nguyên, trang vẫn chạy đúng nhưng nặng thêm phần điều khoản pháp lý không ai đọc ở trang chủ. Hệ quả chọn A: sửa một dòng. |

### W8. `connection()` vs `io()` trong Route Handler

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/advanced-patterns.md:90` SSE Route Handler là "one of the rare legitimate use cases for `connection()`": phải chờ request thật, chặn prefetch. `docs/data-fetching.md:29-31` "Prefer `io()`" viết cho RSC. |
| (2) Docs chính thức | `io.md:87`: ngoài scope cache, hai hàm "behave the same"; "reach for `connection()` only when you need to wait for a real user request". `NEXT/01-getting-started/15-route-handlers.md:89,124`: GET handler bị prerender nếu không đọc request/cookies/`connection()`. POST không bao giờ bị cache (`:85`). |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: vừa-cao. |
| (4) Nên chọn | Giữ `connection()` trong 7 handler: chúng đọc phiên người dùng, tức là cần request thật, đúng câu "only when" của docs. Thêm một dòng vào `dashboard-data.md`/skill: "Route Handler dùng `connection()`". Lưu ý audit nói "docs prefer io() không áp cho route handler" là chưa chính xác: io() cũng chạy được ở đó, chỉ là connection() diễn đạt đúng ý hơn. |
| (5) Giải thích | Hai hàm làm gần như cùng việc ở đây: báo cho Next "đừng làm sẵn, chờ người dùng gọi". Giữ connection() vì nó nói rõ ý "cần người dùng thật". Hệ quả: chỉ thêm một dòng tài liệu. |

Link docs: https://nextjs.org/docs/app/api-reference/functions/io (đã fetch).

### W9. CopilotProvider (~400 dòng) không key theo user, giữ dữ liệu server trong context

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Giữ state là chủ ý: `docs/performance-optimization.md:45` "keeping `CopilotProvider` state"; `copilot-provider.tsx:126-131` "so a chat continues when the panel expands into the page". Quy tắc key: `.claude/rules/client-state.md` "A store with user data is keyed by user id (`<Provider key={userId}>`)". `docs/data-fetching.md:418-419` nhắc Activity giữ state. |
| (2) Docs chính thức | https://nextjs.org/docs/app/guides/preserving-ui-state mục "State and authentication": Activity giữ state "across navigations, including authentication changes"; logout nên dùng full reload; hoặc "key it by user ID". Giữ tối đa 3 route. |
| (3) Kết luận | Code cần đổi (nhỏ). Chắc chắn: vừa (chưa thử chạy). Phần "giữ dữ liệu server trong context" thì có lý do (chat stream là state client vốn có), không phải lỗi. |
| (4) Nên chọn | Đăng xuất thường đi qua Keycloak (`features/auth/actions.ts:147-156`, URL ngoài) nên là full reload, an toàn. Lỗ còn lại: `deleteAccountAction` (`:141-144`) `redirect` nội bộ, chuyển trang mềm; sau đó "Xem nhà demo" (`startDemoAction`) cũng chuyển mềm vào dashboard, layout cũ có thể còn trong Activity với `threads` của người vừa xóa. Cách rẻ nhất: sau khi xóa tài khoản, phía client điều hướng bằng `window.location` (đúng gợi ý của docs). Cách đầy đủ: `key={userId}` trên provider, nhưng layout phải đọc session trong một `<Suspense>` (thêm một component async). Chọn cách rẻ trước. |
| (5) Giải thích | Cách A: sau khi xóa tài khoản thì tải lại hẳn trang, mọi dữ liệu cũ trong trình duyệt bị xóa sạch. Cách B: gắn bộ nhớ trợ lý với từng người dùng, đổi người là tự làm mới, đúng hơn về lâu dài nhưng sửa nhiều hơn. Hệ quả: A sửa vài dòng, bịt được lỗ duy nhất đang thấy. |

### W10. CSP không nonce, CSP lặp ở hai next.config

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `apps/dashboard/next.config.ts:6-8` và `apps/web/next.config.ts:6-9` "nonces force dynamic rendering of every page and are incompatible with Partial Prerendering". Hai CSP khác nhau có chủ ý: dashboard có `form-action` Keycloak + Google và `media-src blob:` cho giọng Wappi (`:12-16,25`); web "makes no API calls and submits no forms" (`:9`). |
| (2) Docs chính thức | `NEXT/02-guides/content-security-policy.md:38` nonce "must use dynamic rendering"; `:397` "Partial Prerendering (PPR) is incompatible with nonce-based CSP"; `:426-427` mẫu không nonce dùng đúng `'unsafe-inline'`; `:458` SRI dạng hash còn experimental. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs (nếu muốn, thêm một dòng vào `docs/providers.md`). Chắc chắn: cao. |
| (4) Nên chọn | Giữ. Không dồn về package chung: chỉ trùng khoảng 8 directive, khác nhau ở phần quan trọng; một package mới cho 15 dòng trái `.claude/rules/monorepo.md` tinh thần "extract only with a second consumer" (có 2 consumer nhưng nội dung khác). |
| (5) Giải thích | Cách A (đang dùng): chính sách bảo mật hơi nới để trang vẫn được dựng sẵn, tải nhanh. Cách B: bảo mật chặt hơn với mã ngẫu nhiên mỗi lần tải, nhưng mọi trang phải dựng lại mỗi lần, chậm và tốn máy chủ. Hệ quả chọn A: không đổi gì. |

Link docs: `NEXT/02-guides/content-security-policy.md` (URL công khai: chưa xác nhận).

### W11. Form: useActionState/useOptimistic/next/form vs useTransition + action typed; action import trực tiếp hay qua prop

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Cho phép cả hai: `docs/project-structure.md:94` components được import `actions.ts`; `docs/adding-a-feature.md:129` form mẫu "receives `action` as a prop, so it stays logic-free and testable"; `docs/authentication.md:43` "the Server Action is a prop". Lý do thực tế cho prop: `dashboard/page.tsx:101-102` truyền `undefined` cho khách xem demo để tắt thao tác ghi. `docs/data-fetching.md:450` đã ghi `useTransition` là cách hợp lệ. |
| (2) Docs chính thức | `NEXT/01-getting-started/07-mutating-data.md:22,283,561-590`: gọi Server Function từ event handler (`onClick`) trong `startTransition`/`useTransition` là cách chính thức. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Ghi rõ trong `data-fetching.md` §8.3: toggle, nút một chạm dùng `useTransition` + action có tham số typed; form nhiều trường dùng `useActionState`. Quy tắc prop/import: "nhận qua prop khi caller cần tắt hoặc thay action (khách demo, test); import trực tiếp khi component luôn ghi". Hai docs không mâu thuẫn thật, chỉ thiếu câu phân định. |
| (5) Giải thích | Cách A: nút bật/tắt gọi thẳng hàm lưu, gọn và đúng hướng dẫn của Next. Cách B: biến mọi thứ thành biểu mẫu, dài dòng hơn mà người dùng không thấy khác. Hệ quả chọn A: chỉ thêm hai câu tài liệu. |

## 2. Mobile (wattprint-expo)

### M1. Guard auth trong `_layout` vs quy tắc "route mỏng"

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `AGENTS.md:83-85` chính quy chuẩn đặt guard ở layout: "shown only to a signed-in user (`Stack.Protected` in the root layout)". `docs/architecture.md:14` "app/ routes only: read params, render a screen, layouts, ErrorBoundary, +not-found". `docs/client-state.md:208` "the route guard in `src/app/_layout.tsx`". Quy tắc mỏng `docs/architecture.md:41` nói "Screen logic never lives in `src/app`", không nói về guard. |
| (2) Docs chính thức | https://docs.expo.dev/router/advanced/protected/ (đã fetch): mọi ví dụ đặt `Stack.Protected` trong `_layout.tsx`. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Thêm vào `architecture.md:41`: "Layout được giữ guard và gate điều hướng (Stack.Protected, NoHome)". `(app)/_layout.tsx:12-21` (gate NoHome bằng `useQuery`) cùng loại với guard: quyết định navigator nào hiện. Không cần tách hook. |
| (5) Giải thích | Cách A: cửa vào (layout) tự kiểm "đã đăng nhập chưa, có nhà chưa", đúng mẫu của Expo. Cách B: tách phần kiểm ra một file riêng rồi gọi lại, thêm file mà không thêm lợi ích. Hệ quả chọn A: thêm một câu tài liệu. |

### M2. Tên file `_layout`, `+not-found` vs kebab-case

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/architecture.md:14` tự liệt kê "layouts, ErrorBoundary, +not-found" trong `app/`; `AGENTS.md:85` "`+not-found.tsx` exists". Quy tắc `architecture.md:43` "Naming: kebab-case" không nêu ngoại lệ. Audit tự đánh "Đ (trừ tên đặc biệt Expo Router)" ở R5; S14 là chuyện khác (`noHome.*.json`). |
| (2) Docs chính thức | Tên `_layout`, `+not-found`, `(group)` là quy ước bắt buộc của Expo Router (chưa fetch trang riêng; chưa xác nhận URL). |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Thêm vào `architecture.md:43`: "trừ tên file đặc biệt của Expo Router (`_layout`, `+not-found`, `+native-intent`, `(group)`)". |
| (5) Giải thích | Đây không phải lựa chọn: thư viện bắt đặt tên như vậy. Chỉ cần ghi một câu ngoại lệ để người sau khỏi thắc mắc. Hệ quả: một dòng tài liệu. |

### M3. Query cache toàn app vs cấm feature invalidate key feature khác

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/architecture.md:44` "Cross-feature composition happens in `src/screens` or in routes, never inside a feature." Đã có tiền lệ: `src/screens/no-home/index.tsx:43` invalidate `profileKeys.me` từ screen. Lệch duy nhất: `src/features/auth/hooks/use-account-action.ts:16` dùng key literal `['profile','me']`. |
| (2) Docs chính thức | TanStack Query: key phân cấp, invalidate theo tiền tố (chưa fetch, chưa xác nhận URL). |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs (kèm một sửa code tùy chọn rất nhỏ). Chắc chắn: cao. |
| (4) Nên chọn | Phương án (c) của audit đã là quy tắc có sẵn. Ghi rõ trong `docs/data-fetching.md`: "invalidate key của feature khác thì làm ở `src/screens`". Tùy chọn: chuyển invalidate ở `use-account-action.ts:16` lên screen gọi nó. Không cần `src/lib/query-keys.ts`. |
| (5) Giải thích | Cách A (đang có): màn hình, nơi ghép các phần lại, chịu trách nhiệm báo "dữ liệu phần kia cũ rồi". Cách B: cho các phần gọi thẳng nhau, nhanh nhưng làm rối ranh giới mà lint đang giữ. Hệ quả chọn A: thêm một câu tài liệu. |

### M4. Key `/homes/current` không chứa id nhà/người dùng

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Đổi tài khoản đã xử lý: `docs/client-state.md:211-213` `signOutAndClear` gọi `queryClient.clear()` và "`useSessionGate` repeats the cleanup when a signed-in session ends or its user changes" (`src/lib/session.ts:28-29`, `src/hooks/use-session-gate.ts:39`). Đổi nhà trong cùng tài khoản: chỉ từ màn NoHome (`use-accept-invite`, `use-view-demo-home` chỉ được gọi ở `src/screens/no-home/index.tsx`), và `use-set-active-home.ts:9-10` chỉ đặt `householdKeys.home`. |
| (2) Docs chính thức | TanStack: "key chứa mọi biến queryFn dùng" (repo trích ở `docs/data-fetching.md:25`); URL chính thức chưa fetch. |
| (3) Kết luận | Code cần đổi (nhỏ). Chắc chắn: vừa. Phần "lẫn cache khi đổi tài khoản" của audit/orchestrator là sai. |
| (4) Nên chọn | Tình huống còn hở: rời nhà (về NoHome) rồi nhận lời mời vào nhà khác trong vòng 30 s `staleTime`, cache privacy/billing của nhà cũ có thể hiện lại. Sửa rẻ nhất: ở NoHome sau accept/view demo gọi `queryClient.invalidateQueries()` (toàn bộ) thay vì chỉ key home. Không cần đổi cấu trúc key sang `['home', homeId, ...]`. |
| (5) Giải thích | Cách A: khi vào nhà mới thì đánh dấu mọi dữ liệu là cũ, app tự tải lại, sửa một dòng. Cách B: gắn mã nhà vào mọi khóa dữ liệu, đúng về lâu dài nhưng sửa ở mọi feature. Hệ quả: A bịt lỗ hiện có với chi phí gần bằng không. |

### M5. Uniwind không nhận giá trị runtime nên dùng inline style

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Cấm chỉ áp cho màu: `docs/design-system.md:61,440` ví dụ cấm là `style={{ color: '#333' }}`; skill `references/design-system.md:34`. `.claude/rules/ui.md` "no inline-style rule" nằm trong câu liệt kê những gì skill Expo chung "lose on styling", nên đọc được hai nghĩa. |
| (2) Docs chính thức | https://docs.uniwind.dev/faq.md (đã fetch): inline `style` luôn thắng className; giá trị runtime nên đi qua `data-*` selector (chỉ so bằng) hoặc `useCSSVariable`. Không có cơ chế className cho số tính lúc chạy. |
| (3) Kết luận | Đã có lý do chính đáng, chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Ghi trong `docs/design-system.md` và rule card: "`style` chỉ cho số tính lúc chạy (inset an toàn, %, flexGrow từ dữ liệu); màu và khoảng cách cố định luôn là class". Viết lại câu ở `rules/ui.md` cho khỏi hiểu nhầm. |
| (5) Giải thích | Công cụ style chỉ hiểu các giá trị biết trước; con số tính khi chạy (như chiều cao tai thỏ) phải ghi trực tiếp. Không có lựa chọn khác thực sự. Hệ quả: sửa câu chữ trong tài liệu. |

### M6. React Compiler bật nhưng còn 4 useMemo; lời khuyên memo của FlashList; 5 package không dùng

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Ưu tiên đã được ghi: `docs/performance.md:47-49` "Until a measurement shows row re-renders, do not add manual memoization" và `:142`; `docs/components.md:179` không thêm useMemo mới. Audit D16 "cần câu ưu tiên" là sai. Package: `README.md:6` Stack gồm "TanStack Query/Form/Pacer"; `README.md:198` Pacer "chosen by the user" (nhưng câu "used only via `useDebouncedValue`" sai, 0 chỗ dùng); `docs/work/2026-12-05-mobile-full-mock/spec.md:144` định dùng victory-native + Skia cho biểu đồ; `docs/architecture.md:49` money/stats/devices "being rebuilt"; `docs/data-fetching.md:31` FlashList cho list dài. |
| (2) Docs chính thức | https://react.dev/learn/react-compiler/introduction (đã fetch): với code có sẵn "leaving existing memoization in place (removing it can change compilation output)"; code mới để compiler lo. FlashList: `docs/performance.md:37` trích https://shopify.github.io/flash-list/docs/fundamentals/performance (chưa fetch lại). |
| (3) Kết luận | Cần chủ dự án quyết (phần package). Phần useMemo: đã có lý do, không sửa (chắc chắn cao). |
| (4) Nên chọn | useMemo: giữ 4 chỗ (`home-edit-sheet.tsx:79,92`, `privacy.tsx:90,95`), đúng khuyến nghị React. Package: nếu biểu đồ v2 của money/stats làm trong đợt tới thì giữ Skia + victory-native + FlashList; gỡ `@tanstack/react-form` và `@tanstack/react-pacer` nếu chưa có form/ô tìm kiếm nào sắp làm (Pacer là lý do giữ `react-dom`, `README.md:218`). Sửa `README.md:198`. |
| (5) Giải thích | Cách A: giữ các thư viện vẽ biểu đồ vì sắp dùng, gỡ hai thư viện form/hẹn giờ chưa có chỗ dùng. Cách B: giữ hết như kế hoạch ban đầu, app nặng và build Android vẫn cần mẹo CMake cho Skia. Hệ quả: A gọn hơn; quyết theo lộ trình màn hình của chủ dự án. |

### M7. Backend trả `detail` tiếng Anh; client so chuỗi 'Inactive user'

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | `docs/data-fetching.md:3` "Backend refusals carry a stable `code` next to `detail`: read it with `errorCode` ..., never match the English text." Code trái quy tắc: `src/features/auth/auth-error.ts:18` (`detail === 'Inactive user'`), `:17` (409 theo status). Backend có mã: `services/account/account_service/utils/exceptions.py:31` `inactive_user`; `tests/test_gateway.py:83-86` xác nhận mã đi qua gateway. Comment `auth-error.ts:4` "FastAPI answers `{detail}`" đã cũ. |
| (2) Docs chính thức | Không cần: đây là hợp đồng nội bộ (`libs/wattprint_common/exceptions.py` `AppError.code`). |
| (3) Kết luận | Code cần đổi (nhỏ). Chắc chắn: cao. Còn chuyện "backend trả detail theo ngôn ngữ": không nên, quy ước repo đã chọn map `code` ở client. |
| (4) Nên chọn | Đổi `auth-error.ts:17-18` sang `code === 'email_taken'` / `'inactive_user'`; sửa comment `:4`. Giữ `detail` tiếng Anh cho log/dev. Text2sql trả tiếng Việt là nội dung chat, không phải thông báo lỗi, nên không phải tiền lệ. |
| (5) Giải thích | Cách A: máy chủ gửi kèm một mã lỗi cố định, app tự dịch sang tiếng Việt hay tiếng Anh, đổi câu chữ không làm hỏng app. Cách B: máy chủ tự viết câu theo ngôn ngữ người dùng, phải sửa cả backend và mọi dịch vụ. Hệ quả chọn A: sửa 2 dòng ở app. |

### M8. Zod schema của mock tự đặt; 6 domain còn mock dù backend có API

| Câu hỏi | Trả lời |
|---|---|
| (1) Docs repo | Mock-first là yêu cầu của chủ dự án: `docs/work/2026-12-05-mobile-full-mock/intent.md:5` "remake thử full app ... (mock), chưa cần nối chức năng thật"; `:7` "chưa nối API". `spec.md:136` "Đổi sang API thật chỉ thay `queryFn` và mutation". Tiền lệ map DTO → schema app: `docs/work/2026-12-06-mobile-auth-stage2-3/report-T4.md:9` (household map snake_case sang `Home`). Docs còn ghi `schemas.ts` là "Zod DTOs" (`docs/architecture.md:19`). Audit X5 "schema không bao giờ được parse" sai: mọi `mock-data.ts` gọi `.parse` (ví dụ `src/features/household/mock-data.ts:3`). |
| (2) Docs chính thức | Không áp dụng. |
| (3) Kết luận | Cần chủ dự án quyết (thứ tự nối API). Phần schema: chỉ sửa docs. Chắc chắn: cao. |
| (4) Nên chọn | Sửa `architecture.md:19` thành "schema app (view model); `api.ts` parse DTO backend rồi map sang", đúng cái household đang làm. Câu `spec.md:136` lạc quan: khi nối thật còn phải viết DTO + map ở `api.ts`. Thứ tự nối: billing và energy trước (màn Now dùng), sau đó alerts/plan/devices/copilot. |
| (5) Giải thích | Cách A: giữ dữ liệu giả cho tới khi giao diện chốt, nối máy chủ dần từng phần. Cách B: nối ngay cả 6 phần, app có số thật sớm hơn nhưng tốn công lớn trong lúc giao diện còn đổi. Hệ quả: quyết theo hạn nộp và ưu tiên demo. |

## 3. Audit trước kết luận "sai chuẩn/thừa/xung đột" nhưng docs đã ghi lý do

| Phát biểu của audit | Lý do đã ghi (đường dẫn:dòng) |
|---|---|
| Next §4.2: io() trước cache "mất static shell", gợi ý bắt lỗi trong scope cache | `docs/work/2026-11-24-ci-build-no-backend/spec.md:12-14,21`; phương án thay thế không hơn (`docs/data-fetching.md:204`) |
| Next #9, §4.4: Guard + `forbidden()` trả 200 | `docs/authentication.md:57` mọi vai trò có `account:view`; `docs/routing-and-layouts.md:329` chấp nhận 200; `apps/dashboard/proxy.ts:72-74` |
| Next §4.3: refresh token trong proxy | `docs/authentication.md:28` |
| Next #12: "docs prefer io() không áp cho route handler" | `docs/advanced-patterns.md:90`; `io.md:87` hai hàm như nhau ngoài scope cache |
| Next #11: hardcode VN | `apps/dashboard/i18n/request.ts:24` (lý do trong code, docs chưa cập nhật) |
| Next #13, §4.9: CopilotProvider "mirror server data" | `docs/performance-optimization.md:45`; `copilot-provider.tsx:126-131` (phần key theo user vẫn đúng là thiếu) |
| Next #14/#15: form và prop/import "mâu thuẫn" | `docs/project-structure.md:94` + `docs/adding-a-feature.md:129` + `docs/authentication.md:43`; `NEXT/01-getting-started/07-mutating-data.md:283` |
| Next #28: web thiếu scope messages là "sai" | `docs/internationalization.md:25` quy tắc chỉ ghi cho dashboard (vẫn nên sửa, nhưng là thiếu, không phải sai chuẩn) |
| Next "Thừa": CSP lặp ở 2 next.config | `apps/dashboard/next.config.ts:11-16,24-25` vs `apps/web/next.config.ts:9`: nội dung khác có chủ ý |
| Expo X-stack 1: guard trong `_layout` | `AGENTS.md:83-85`; `docs/architecture.md:14` |
| Expo X-stack 2 / R5: tên `_layout`, `+not-found` | `docs/architecture.md:14`; `AGENTS.md:85` |
| Expo X-stack 3: không invalidate được key feature khác | `docs/architecture.md:44`; tiền lệ `src/screens/no-home/index.tsx:43` |
| Expo X-stack 4 / S7: lẫn cache khi đổi tài khoản | `docs/client-state.md:211-213`; `src/hooks/use-session-gate.ts:39` |
| Expo D16: thiếu câu ưu tiên compiler vs FlashList | `docs/performance.md:47-49,142` |
| Expo X3: 4 useMemo thừa | Khuyến nghị React: giữ memo có sẵn (react.dev, đã fetch) |
| Expo X5: schema mock không bao giờ parse | `src/features/*/mock-data.ts` đều `.parse` (ví dụ household `:3`); `docs/work/2026-12-05-mobile-full-mock/spec.md:136` "parse lúc nạp" |
| Expo X1 (một phần): Pacer/Form/Skia/victory "thừa" | `README.md:6,198` (Pacer do user chọn); `mobile-full-mock/spec.md:144` (victory + Skia cho biểu đồ); `docs/architecture.md:49` |
| Expo T2: 6 domain còn mock là "thiếu" | `docs/work/2026-12-05-mobile-full-mock/intent.md:5,7` user yêu cầu mock trước |
| Expo X4: `_layout.ios.tsx` thừa | `docs/architecture.md:17` "NativeTabs on iOS"; skill `references/architecture.md:11` (chủ ý giữ, dù README nói chỉ Android) |
| Expo nói "chưa kiểm `docs/work/**`" | Chính vì bỏ qua thư mục này nên sót các lý do ở M8, X5, T2 |

## 4. Thẩm định toàn bộ phát hiện backend (audit-fastapi-conventions + audit-soa-requirements)

Một subagent kiểm 79 phát hiện; tôi kiểm chéo ngẫu nhiên 2 điểm (C15 `events.py:42` `uuid.uuid4()`, C23 `envoy.yaml:168,175,185,208` có
`unavailable`): đúng như ghi. Phân loại: (A) đúng, sửa code; (B) đúng, chỉ sửa docs; (C) audit sai hoặc đã có lý do, bỏ; (D) chủ dự án quyết.

### 4.1 audit-fastapi-conventions.md

| mã | loại | hành động | cỡ | Link docs |
|---|---|---|---|---|
| 1.1 | A | thêm root `services/notification/notification_service` vào `check_ownership.py:106-111` | nhỏ | không cần |
| 1.2 | D | `consented_sql` về account, hay cho scanner quét `libs/` | nhỏ | không cần |
| 1.3 | C | đã ghi ở `docs/debt.md` M4 | - | không cần |
| 1.4 | A | thêm `services/{account,copilot}/alembic/versions/**` vào ruff `exclude`; sửa AGENTS.md | nhỏ | https://docs.astral.sh/ruff/settings/ |
| C1 | A | `tools/routes/export.py`, `internal.py` đổi `HTTPException` sang `AppError` có `code` | nhỏ | không cần |
| C2 | D | 401 hay 403 cho khóa dịch vụ sai (test đang ghim 401) | nhỏ | không cần |
| C3 | C | khác biệt chủ ý `docs/work/2026-12-04-agent-merge/plan.md:149` | - | không cần |
| C5 | A (+B) | energy→text2sql dùng `ServiceClient`; ghi copilot stream và Keycloak là ngoại lệ ở target §4 | nhỏ | không cần |
| C6 | B | sửa `target.md:91` theo `analytics_sync.py:136` (không retry) | nhỏ | không cần |
| C8 | A | breaker đếm lỗi theo lời gọi, dừng khi mở; thêm test `retries>0` | nhỏ | không cần |
| C10 | A | `membership.py:18,50` evict mục hết hạn | nhỏ | không cần |
| C11 | C | 5xx đã thành 503; 4xx bắt ở `weekly.py:73` | - | không cần |
| C13 | C | `reject(requeue=True)` + DLQ sau 6 lần là thiết kế (`target.md:102,142`) | - | https://www.rabbitmq.com/docs/quorum-queues |
| C14 | C | đã có `shortcut:` `events.py:80` | - | https://www.rabbitmq.com/docs/publishers |
| C15 | A | `events.py:42` đổi sang `uuid.uuid7()` theo `design.md:81` | nhỏ | https://docs.python.org/3/library/uuid.html |
| C16 | A | gom vòng reconnect 3 chỗ vào libs, reset backoff | nhỏ | không cần |
| C17 | C | không quy chuẩn nào đòi | - | không cần |
| C18 | C | đã là debt (M4) | - | không cần |
| C19 | A | heartbeat cho vòng nền notification | vừa | không cần |
| C20 | C | hạ tầng tách khỏi danh sách service (`target.md:201`) | - | chưa xác nhận URL |
| C21 | D | uv workspace hay sửa câu target §9 | vừa/nhỏ | https://docs.astral.sh/uv/concepts/projects/workspaces/ |
| C22 | D | khóa dịch vụ theo cặp hay sửa target §8 (rủi ro đã ghi `threats.md:22`) | nhỏ/vừa | không cần |
| C23 | A | bỏ `unavailable` (chỉ gRPC); thêm `reset` nếu cần | nhỏ | https://www.envoyproxy.io/docs/envoy/latest/configuration/http/http_filters/router_filter |
| C24 | C | `target.md:121` Envoy ghi đè header | - | không cần |
| C26 | C | `envoy.yaml:154`; web là BFF | - | không cần |
| C27 | A | chỉ retry ghi khi lỗi kết nối, hoặc ping SSE | nhỏ | https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/route/v3/route_components.proto ; https://fastapi.tiangolo.com/tutorial/server-sent-events/ |
| C28 | A (+D) | 2 route text2sql đi qua service; luật phân lớp cho service khác do chủ quyết | nhỏ | không cần |
| C30 | D | có thêm luật repository không | - | không cần |
| C31 | B | sửa câu mở đầu `modules/README.md:3` | nhỏ | không cần |
| C32 | C | không có quy chuẩn tên `model_`/`repo_` | - | không cần |
| C33 | C | không có quy chuẩn tên config | - | không cần |
| C34 | C | không có luật "tb_ số ít" | - | không cần |
| C37 | A | `StreamingResponse` → `EventSourceResponse` (skill đòi; FastAPI có từ 0.135, tự ping) | vừa | https://fastapi.tiangolo.com/tutorial/server-sent-events/ |
| C38 | A | bọc `predict()` bằng `asyncio.to_thread` (chưa đo) | nhỏ | https://fastapi.tiangolo.com/async/ |
| C39 | C | lý do ở `agent-merge/plan.md:149` | - | không cần |
| C40 | B | thêm ngoại lệ `retention.py:33` vào `data.md` và debt | nhỏ | không cần |
| C42 | B | thêm ~10 mục `shortcut:` còn thiếu vào debt (audit thổi phồng 22) | nhỏ | không cần |
| C43 | C | audit trích sai luật libs | - | không cần |
| C45 | B | sửa `.claude/rules/tests.md` theo cách import hiện tại | nhỏ | không cần |
| C46 | D | debt M5 hẹn sau 2026-12-10, cần chủ duyệt | vừa | không cần |
| D1 | B | xóa link `/docs` ở `README.md:112` | nhỏ | không cần |
| D2 | B | bỏ link tới `report/` đã xóa (không dựng lại) | nhỏ | không cần |
| D3 | B | sửa target §4 cùng C5, C6 | nhỏ | không cần |
| D4 | D | như C22 | nhỏ | không cần |
| D5 | B | thêm insight vào hàng energy `modules/README.md` | nhỏ | không cần |
| D6 | B | đo lại hoặc xóa số cũ `design.md:137,176` | nhỏ | không cần |
| D7 | B | sửa comment `outbound.py:16` | nhỏ | không cần |
| D8 | B | như C45, C40 | nhỏ | không cần |
| D9 | C | tên gọi đã giải thích trong README | - | không cần |
| D10 | C | không có luật ngôn ngữ | - | không cần |
| D11 | B | trùng 1.4 | nhỏ | https://docs.astral.sh/ruff/settings/ |

### 4.2 audit-soa-requirements.md (M3, M5, M7, M8, B)

| mã | loại | hành động | cỡ | Link docs |
|---|---|---|---|---|
| M3-1 | B | chạy lại `export_openapi.py` (thiếu 3 route guest) | nhỏ | không cần |
| M3-2 | A | khai `responses=` 4xx cho route text2sql, xuất lại | vừa | chưa xác nhận URL |
| M3-3 | D | có khai 503/504 không (đề không bắt) | nhỏ | không cần |
| M3-4 | C | đề đòi ≥10 request, đã có 60 | - | không cần |
| M5-1 | A (+B) | như C5 | nhỏ | không cần |
| M5-2 | C | `target.md:95` | - | không cần |
| M5-3 | A | xóa `NOTIFICATION_URL` thừa ở core | nhỏ | không cần |
| M5-4 | B | requirement-map M5 "Có" → "Một phần" hoặc sửa xong C5 | nhỏ | không cần |
| M5-5 | C | đề chỉ đòi `GET /health` | - | không cần |
| M7-1 | C | `README.md:86`, `deploy.md:29` | - | không cần |
| M7-2 | C | `dataset/archive.zip` có trong git; nên thử một lần trên máy sạch | - | không cần |
| M7-3 | D | jar theme Keycloak: thử lùi theme hay đổi realm | nhỏ | chưa xác nhận URL |
| M7-4 | D | tự động `analytics_setup` hay giải thích khi demo | nhỏ | không cần |
| M7-5 | C | `fault-results.md:172` | - | không cần |
| M7-6 | B | trùng D1 | nhỏ | không cần |
| M7-7 | C | `README.md:112` | - | không cần |
| M7-8 | C | trùng C20 | - | chưa xác nhận URL |
| M8-1 | C | `postman/README.md:5,8`; nhớ bật trước demo | - | không cần |
| M8-2 | B | chạy lại newman ở cổng 21093, thay `newman-run.txt` | vừa | không cần |
| M8-3 | C | `target.md:293` | - | không cần |
| M8-4 | A | `fault_m7.sh:90` đổi thành `btl-wattprint-$1` | nhỏ | không cần |
| M8-5 | B | chạy lại, ghi đủ 3 cột `fault-results.md:121` | vừa | không cần |
| M8-6 | C | `requirement-map.md:17,56` | - | không cần |
| B1 | D | có cần kịch bản demo DLQ không | nhỏ | https://www.rabbitmq.com/docs/quorum-queues |
| B3 | C | `requirement-map.md:28`; đề chỉ cần breaker hoặc bulkhead | - | không cần |
| B4-1 | C | `docs/debt.md` "M7.2: newman is not in CI" | - | không cần |
| B4-2 | C | đề đòi CI hoặc log tập trung; CI đã có | - | không cần |
| B4-3 | B | cập nhật run id sau `gh run list` | nhỏ | không cần |

### 4.3 Đếm theo loại

| Nguồn | A | B | C | D | Tổng |
|---|---|---|---|---|---|
| audit-fastapi-conventions | 14 | 13 | 17 | 7 | 51 |
| audit-soa-requirements | 4 | 6 | 14 | 4 | 28 |
| Web + Mobile (W/M, quy đổi: code cần đổi = A, chỉ sửa docs = B/C, cần quyết = D) | 4 | 12 (đều có lý do, cần sửa docs) | 0 | 3 | 19 |
| Cộng | 22 | 31 | 31 | 14 | 98 |

C5, C28, M5-1 có cả phần A và B, đếm là A. Mục 6 của audit conventions đếm lệch với danh sách (Sai chuẩn ghi 17, liệt kê 19; Thiếu ghi 13, liệt kê 12).

## 5. Chưa kiểm

- Không chạy `next build`, app, emulator, test, newman, `gh`. W9 (lỗ Activity sau xóa tài khoản) và M4 (cache sau rời/nhận nhà) suy từ code, chưa tái hiện.
- Nguyên nhân treo của `"use cache: private"` (W1): chưa kiểm ở upstream Next.
- Trang công khai của next-intl, TanStack Query, FlashList, Expo Router naming: chưa fetch.
- Backend: chưa xem `CONSENT_ENFORCED` của stack đang chạy, chưa đo `predict()`.
- `use-session-gate.ts:32-39`: scope chuyển từ `'stored'` sang `userId` khi user nạp xong có thể gọi `clearUserScope()` ngoài ý muốn; chưa kiểm, ngoài phạm vi.
