# Bản đồ yêu cầu Web nâng cao

Doc này đối chiếu đề cuối kỳ môn Lập trình Web nâng cao ([requirement-web.pdf](../soa/requirement-web.pdf)) với mã trong repo [wattprint-nextjs](https://github.com/daFoggo/wattprint-nextjs) và backend này. Kiểm ngày 2026-12-02. Đường dẫn có tiền tố `web:` nằm trong repo wattprint-nextjs.

Hai chỗ lệch so với đề đã được chấp nhận: backend là FastAPI (không phải NestJS), đăng nhập qua Keycloak (không phải Auth.js). Vì vậy kiến trúc gần nhất là C (Next.js App Router cộng backend REST riêng), và các yêu cầu riêng của NestJS (Interceptor, Exception Filter, DI) không áp dụng.

Trạng thái: **Có**, **Một phần**, **Chưa**.

## Tám nhóm yêu cầu chung

| # | Nhóm | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| 1 | TypeScript | `strict: true` bật trong cấu hình chung; mọi app và package (dashboard, web, keycloak-theme, auth, ui, ui-patterns) kế thừa nó. Chỉ có 1 chỗ dùng `any`, có chú thích tắt lint. Có generic tự viết, utility type (72 dòng dùng `Partial`, `Pick`, `Omit`, `Record` trong dashboard và auth) và type guard. Kiểu dùng chung giữa các tầng: DTO Zod suy ra kiểu cho server và UI | Có | `web:packages/typescript-config/base.json:18`, `web:packages/ui/src/components/hairline/filter-bar.tsx:61-62`, `web:apps/dashboard/lib/http.ts:29` (`apiFetch<T>`), `web:apps/dashboard/features/plan/math.ts:173`, `web:apps/dashboard/lib/errors.ts:17`, `web:apps/dashboard/features/insight/components/watch-list.tsx:30` |
| 2 | Kiến trúc và pattern React | Thư mục theo feature: `apps/dashboard/features/*`. Hook generic: `useShake<T>` và `useInteractionActivity<T>`, nằm trong `web:packages/ui`, chưa có hook generic trong dashboard. Compound component: `DetailSheet*` (Content, Header, Split, List, Main, Pane) dùng chung một Context. Chưa có giải thích lý do chọn pattern trong báo cáo | Một phần | `web:packages/ui/src/components/hairline/field.tsx:50`, `web:packages/ui/src/components/hairline/ui-interaction-motion.ts:26`, `web:apps/dashboard/components/shared/detail-sheet.tsx:69,82,193,220` |
| 3 | State toàn cục | Không dùng Redux Toolkit hay Zustand (không có trong `package.json` nào). Có Context cho state ít đổi: Wappi, sidebar, detail sheet. Dữ liệu server lấy qua Server Component và Server Action, không đẩy vào store | Chưa | `web:apps/dashboard/features/copilot/components/copilot-provider.tsx:93-94`, `web:apps/dashboard/components/layout/sidebar/sidebar.tsx:22` |
| 4 | Hiệu năng | Code-splitting: có `dynamic()` cho nhân vật Wappi ở dashboard và landing, `lazy()` ở theme Keycloak. `useMemo` và `useCallback` có trong provider Wappi. Chưa tìm thấy virtualization hoặc phân trang (grep `virtual`, `tanstack`, `react-window` trả 0 kết quả). Chưa chứng minh có danh sách ≥200 dòng. Lighthouse mobile đo từ 74 đến 77, chưa có số trước và sau tối ưu | Một phần | `web:apps/dashboard/features/copilot/components/wappi-avatar.tsx:15`, `web:apps/web/components/landing/wappi-band.tsx:26`, `web:apps/keycloak-theme/src/kc.gen.tsx:37`, `web:apps/dashboard/features/copilot/components/copilot-provider.tsx:146,333`, `web:docs/debt.md:33` |
| 5 | Kiểm thử | 309 test trong 58 file Vitest, đều xanh (`pnpm -r test`): dashboard 247, auth 34, web 19, ui 9. Gồm unit test hàm, schema, server action và route handler với mock API. Chưa có test component với React Testing Library: không có `@testing-library` trong repo, môi trường test là `node`. Coverage chưa đo được: `pnpm test --coverage` báo thiếu `@vitest/coverage-v8`. Có 2 spec Playwright (smoke, lịch sử chat) | Một phần | `web:apps/dashboard/vitest.config.ts`, `web:apps/dashboard/e2e/smoke.spec.ts` |
| 6 | Xác thực và phân quyền | Đăng ký và đăng nhập do Keycloak (`registrationAllowed: true`, Google hoặc email). Vai trò thật nằm ở backend: owner, member, viewer, cộng mức chi tiết `full` hoặc `daily`; ma trận ở bảng dưới. Phía web chỉ có một quyền `account:view`. Bảo vệ nhiều lớp: `proxy.ts` chặn route, `requirePermission` kiểm lại trong trang và route handler, backend kiểm lần cuối | Một phần | `keycloak/realm/wattprint-realm.json:14`, `web:apps/dashboard/proxy.ts`, `web:apps/dashboard/lib/dal.ts:47-53`, `web:packages/auth/src/permissions.ts` |
| 7 | Backend và API | Kiểm đầu vào bằng Zod ở Server Action và route handler; Pydantic ở FastAPI. Mã 401, 403, 404, 409, 422, 429, 503 đều có, nhưng định dạng lỗi chưa thống nhất hoàn toàn (xem bảng lỗi bên dưới). Web gói mọi lỗi 4xx thành `ApiError` | Một phần | `web:apps/dashboard/features/home/actions.ts:36-37`, `web:apps/dashboard/app/api/copilot/chat/route.ts:23`, `web:apps/dashboard/lib/errors.ts:2`, `app/common/exceptions.py:69-72` |
| 8 | Render và SEO | Cache Components bật ở cả hai app. Landing có Metadata API, sitemap có hreflang vi và en, robots, JSON-LD. Có `error.tsx` ở dashboard (2 file) và `not-found.tsx` ở cả hai app. Không có `loading.tsx` nào; thay bằng `<Suspense>` trong trang. Landing chưa có `error.tsx`. Bảng render theo trang ở dưới | Một phần | `web:apps/dashboard/next.config.ts:43`, `web:apps/web/next.config.ts:40`, `web:apps/web/app/sitemap.ts`, `web:apps/web/components/landing/structured-data.tsx:51` |
| + | Git, `.env.example`, secret, mobile | Có `.env.example` cho dashboard và web. Không tìm thấy secret trong lịch sử (tìm `sk-or-` và file `.env`: không có). `.mcp.json` và `opencode.json` được commit nhưng chỉ chứa URL và lệnh, không có khóa. Lịch sử web: 93 commit, 2 tác giả (89 và 4). Có app mobile riêng (Expo) | Một phần | `web:apps/dashboard/.env.example`, `web:.mcp.json` |

## Ma trận phân quyền (nhóm 6)

Quyền do backend quyết định. Cột là vai trò trong nhà, hàng là nhóm thao tác. "Daily" là thành viên bị giới hạn số liệu theo ngày.

| Thao tác | owner | member (full) | member (daily) | viewer (khách demo) | Nguồn |
|---|---|---|---|---|---|
| Xem tổng quan, thiết bị, hóa đơn, cảnh báo, kế hoạch | có | có | có, chuỗi số liệu chỉ theo ngày | có | `app/modules/energy/routes/dashboard.py:25` |
| Số liệu mịn hơn ngày: `/energy/stream`, `/energy/activity`, `/expected` | có | có | 403 `detail_restricted` | có | `app/modules/home/dependencies.py:37`, `app/modules/energy/routes/devices.py:71` |
| Sửa cảnh báo, gửi phản hồi, tạo và xóa watch | có | có | có | 403 `home_read_only` | `app/modules/insight/routes/alerts.py:63,75`, `app/modules/insight/routes/watches.py:26,42` |
| Tạo và dừng kế hoạch tiết kiệm | có | có | có | có (kế hoạch là của riêng người dùng) | `app/modules/insight/routes/plans.py:33-35` |
| Chat Wappi | có | có | có, số liệu chỉ theo ngày | có, công cụ ghi (watch) bị từ chối | `app/modules/copilot/routes/copilot.py:53`, `app/modules/copilot/services/tools.py:1294-1301` |
| Sửa thông tin nhà | có | 403 `home_owner_required` | 403 | 403 `home_read_only` | `app/modules/home/services/home.py:41` |
| Mời, đổi mức chi tiết, xóa thành viên; xóa lịch sử | có | 403 | 403 | 403 | `app/modules/home/services/members.py:43`, `app/modules/home/services/home.py:96` |
| Rời nhà | không (xóa tài khoản) | có | có | không | `app/modules/home/services/members.py:165-167` |
| Xóa tài khoản | chỉ khi không còn thành viên (409 `home_has_members`) | có | có | có | `app/modules/auth/services/account.py:34-40` |
| `GET /users` (danh sách người dùng) | vai trò realm `admin` | không | không | không | `app/modules/auth/dependencies.py:49-58` |

## Bảng lỗi (nhóm 7)

| Nguồn | Ví dụ | Dạng thân |
|---|---|---|
| `AppError` của backend | 403 `home_read_only` | `{"detail": "...", "code": "home_read_only"}` (có thể thêm trường, ví dụ `purpose`) |
| FastAPI, thiếu token | 401 | `{"detail":"Not authenticated"}` |
| FastAPI, không có route | 404 | `{"detail":"Not Found"}` |
| FastAPI, đầu vào sai | 422 | `{"detail":[{...}]}` (mảng, mô tả trong `HTTPValidationError`) |

Mẫu 401, 404 lấy bằng `curl` từ `localhost:11093`. `/openapi.json` khai 200, 201, 204 và 422, không khai 4xx nghiệp vụ.

## Render theo trang (nhóm 8)

Cả hai app bật `cacheComponents`, nên trang tĩnh phần vỏ và phần theo người dùng nằm trong `<Suspense>`. Dữ liệu theo người dùng dùng `"use cache: private"` (`web:apps/dashboard/lib/dal.ts:27`).

| Trang | Kiểu | Lý do | Nguồn |
|---|---|---|---|
| Landing `/`, `/privacy`, `/terms` (web) | tĩnh theo ngôn ngữ (`generateStaticParams`) | nội dung không đổi theo người dùng, cần SEO | `web:apps/web/app/[locale]/layout.tsx:16` |
| `/sign-in` | động nhẹ, có metadata | chuyển hướng nếu đã đăng nhập | `web:apps/dashboard/proxy.ts` |
| `/dashboard/*` (12 trang: tổng quan, thiết bị, hóa đơn, thống kê, cảnh báo, kế hoạch, cài đặt, riêng tư, Wappi) | động theo người dùng | dữ liệu riêng, không cần SEO | `web:apps/dashboard/app/[locale]/(dashboard)` |
| `/api/copilot/chat` | route handler, luồng SSE | chuyển tiếp chat tới backend | `web:apps/dashboard/app/api/copilot/chat/route.ts` |

## Đề tự chọn và nộp bài

| Mục | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|
| ≥3 vai trò kể cả khách | Khách vãng lai, khách demo (viewer), owner, member, viewer | Có | `app/modules/home/models/model_home_member.py:19` |
| ≥5 thực thể có quan hệ | `tb_home`, `tb_home_member`, `tb_meter`, `tb_device`, `tb_bill` (và nhiều bảng khác) | Có | `app/modules/home/models/` |
| ≥1 nghiệp vụ khó | Hóa đơn điện bậc thang có VAT, chia theo ngày khi biểu giá đổi giữa kỳ | Có | `app/modules/billing/services/bill.py` |
| Giảng viên duyệt đề xuất | Chưa có bằng chứng trong repo | Chưa | không có |
| README có tài khoản demo từng vai trò, seed | README hướng dẫn bấm "Xem nhà demo"; không liệt kê tài khoản theo vai trò. Có script seed | Một phần | `web:README.md:31,68`, `scripts/seed_demo_homes.py` |
| Báo cáo ≤20 trang, video demo | Chưa kiểm trong repo này; có `web:docs/demo-video.md` | Chưa kiểm | `web:docs/demo-video.md` |
| Commit từng thành viên | 2 tác giả trong 93 commit của repo web | Một phần | `git shortlog -sne` |
