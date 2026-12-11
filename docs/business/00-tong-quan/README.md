# 00. Tổng quan nghiệp vụ WattPrint

Bộ tài liệu này mô tả nghiệp vụ của web và backend. Ứng dụng di động nằm ngoài phạm vi.

## Mục lục

Bảng dưới đây liệt kê chín chương cùng số nghiệp vụ và số decorator FastAPI của mỗi chương.

| Chương | Phạm vi | Nghiệp vụ | Decorator FastAPI |
|---|---|---:|---:|
| [01. Tài khoản, xác thực và quyền riêng tư](../01-tai-khoan-xac-thuc/README.md) | OIDC, Keycloak, demo, hồ sơ, consent, xuất và xóa tài khoản, thời hạn lưu giữ | 14 | 15 |
| [02. Hộ gia đình](../02-ho-gia-dinh/README.md) | Hồ sơ hộ, thành viên, mã mời, quyền dữ liệu và xóa lịch sử hộ | 10 | 14 |
| [03. Năng lượng và thiết bị](../03-nang-luong-thiet-bi/README.md) | Tổng quan, chuỗi công tơ, thiết bị, thời tiết, NILM, dữ liệu demo và API nội bộ của Core | 14 | 13 |
| [04. Hóa đơn tiền điện](../04-hoa-don-tien-dien/README.md) | Kỳ hiện tại, biểu giá, lịch sử, dự báo hộ và thiết bị | 4 | 4 |
| [05. Kế hoạch và cảnh báo](../05-ke-hoach-canh-bao/README.md) | Kế hoạch, cảnh báo, watch, nhóm hộ so sánh và điện kỳ vọng | 15 | 16 |
| [06. Thông báo](../06-thong-bao/README.md) | Tùy chọn, cảnh báo và tổng kết tuần qua email và FCM, danh sách thông báo Android, Telegram vận hành | 8 | 7 |
| [07. Trợ lý Copilot](../07-tro-ly-copilot/README.md) | Wappi, hội thoại, công cụ, đánh giá, widget và giọng nói | 12 | 13 |
| [08. Text2SQL](../08-text2sql/README.md) | Quản trị nguồn, siêu dữ liệu, chỉ mục và truy vấn phân tích | 16 | 64 |
| [09. Công khai và landing](../09-cong-khai-landing/README.md) | Giới thiệu, bản thử Wappi, pháp lý, metadata và header bảo mật | 8 | 0 |
| **Tổng** | | **101** | **146** |

Số decorator đếm theo từng service, kể cả healthcheck. Route authz nhận bảy phương thức trong một decorator và được tính một lần.

## Bản đồ route

Mỗi zone Next.js có route riêng:

| Zone | page.tsx | layout.tsx | route.ts | Metadata |
|---|---:|---:|---:|---|
| Dashboard | 18 | 5 | 10 | robots.ts |
| Web | 4 | 1 | 0 | robots.ts, sitemap.ts |

Slot `@crumbs` có thêm 14 trang breadcrumb. Mỗi zone có một not-found.tsx. URL tiếng Việt không có tiền tố, URL tiếng Anh thêm `/en`. Route handler của Dashboard giữ nguyên URL ở cả hai ngôn ngữ. [Dashboard app](../../../../wattprint-nextjs/apps/dashboard/app) · [Web app](../../../../wattprint-nextjs/apps/web/app) · [Locale](../../../../wattprint-nextjs/apps/dashboard/i18n/routing.ts) · [Cấu hình multi-zone](../../../../wattprint-nextjs/apps/web/next.config.ts)

| Zone | Route trang | Màn và điều hướng |
|---|---|---|
| Web | `/`, `/privacy`, `/terms`, `/[...rest]` | 09-MH-01 đến 09-MH-04. Landing dẫn tới đăng nhập. Route catch-all dẫn về landing. |
| Dashboard | `/`, `/sign-in`, `/[...rest]` | 01-MH-09, 01-MH-01, 01-MH-10. Gốc của zone chuyển tới Dashboard. Trang sign-in mở Keycloak theo Google hoặc email, hoặc tạo khách demo. |
| Dashboard | `/dashboard`, `/dashboard/statistics`, `/dashboard/devices`, `/dashboard/devices/[id]` | 03-MH-01 đến 03-MH-04. Tổng quan dẫn đến thiết bị, hóa đơn hoặc cài đặt. Danh sách thiết bị dẫn đến chi tiết, kế hoạch và watch. |
| Dashboard | `/dashboard/bill` | 04-MH-01. Hóa đơn dẫn đến kế hoạch. Lịch sử kỳ dẫn đến thống kê. |
| Dashboard | `/dashboard/plan`, `/dashboard/plan/history`, `/dashboard/plan/[id]`, `/dashboard/alerts` | 05-MH-01 đến 05-MH-04. Kế hoạch dẫn đến lịch sử và bản ghi. Cảnh báo dẫn đến thiết bị hoặc cài đặt thông báo. |
| Dashboard | `/dashboard/settings`, `/dashboard/settings/account`, `/dashboard/settings/notifications`, `/dashboard/settings/privacy`, `/dashboard/settings/members` | 02-MH-01, 01-MH-02, 06-MH-01, 01-MH-03 và 02-MH-03. Bốn tab cài đặt dùng chung layout. Trang thành viên chỉ dành cho chủ nhà và mở từ tab Nhà. |
| Dashboard | `/dashboard/copilot` và panel Wappi trên các trang Dashboard | 07-MH-01. Panel mở trang Copilot và giữ hội thoại hiện tại. |
| Keycloak | Mẫu đăng nhập, đăng ký và đặt lại mật khẩu trong JAR | 01-MH-04 đến 01-MH-06. Đăng nhập, đăng ký, bật 2FA (`CONFIGURE_TOTP`), liên kết Google (`idp_link:google`) và liên kết đặt lại mật khẩu trong email mở trang Keycloak; tên, email, mật khẩu, phiên, hủy liên kết Google, tắt 2FA và yêu cầu quên mật khẩu chạy native trong Dashboard và app. |

Proxy đưa khách chưa đăng nhập từ `/dashboard/*` về `/sign-in`. Sau khi có phiên, quyền người dùng và quyền hộ quyết định nội dung. Khi người dùng chưa có hộ, nhiều trang Dashboard hiển thị `NoHome` để nhập mã mời hoặc xem demo. [Proxy](../../../../wattprint-nextjs/apps/dashboard/proxy.ts) · [DAL](../../../../wattprint-nextjs/apps/dashboard/lib/dal.ts) · [NoHome](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/_components/no-home.tsx)

## Ma trận API và màn

Các đường dẫn FastAPI dưới đây lược tiền tố `/api/v1`. Mỗi chương ghi phương thức, quyền, handler và API nội bộ.

| Màn | API hoặc handler chính | Dữ liệu và thao tác |
|---|---|---|
| Đăng nhập, demo, tài khoản, quyền riêng tư (01) | Keycloak OIDC, `/demo/homes`, `/demo/homes/{key}/guest`, `/demo/homes/{key}/view`, `/demo/homes/{key}/guest/mobile`, `/demo/guest/refresh`, `/demo/guest/logout`, `/users/me`, `/users/me/account`, `/users/me/sessions*`, `/users/me/step-up*`, `/users/me/password`, `/users/me/email*`, `/users/me/identities/google`, `/users/me/totp`, `/users/password-reset`, `/users/me/consents`, `/users/me/consents/{purpose}`, `/users/me/outbound` | `GET /auth/callback`, `GET /auth/expired` và `GET /dashboard/settings/privacy/export` thuộc Dashboard. `DELETE /users/me` đòi xác minh bước hai (step-up) rồi khởi động việc xóa trên mọi service. |
| Cài đặt hộ, thành viên, NoHome, quyền riêng tư của hộ (02) | `/homes/current`, `/homes/provinces`, `/homes/current/members`, `/homes/current/members/{user_id}`, `/homes/current/membership`, `/homes/current/invites`, `/homes/invites/accept`, `/homes/current/privacy`, `/homes/current/history` | Đọc và sửa hộ, mời và nhập mã, quản lý quyền, rời hộ, xem thời hạn lưu giữ và xóa lịch sử. |
| Tổng quan, thống kê, thiết bị (03) | `/energy/overview`, `/energy/series`, `/energy/devices`, `/energy/devices/{device_id}`, `/energy/activity`, `/energy/weather` | Số công tơ, điện theo thiết bị và quyền xem theo giờ hoặc theo ngày. Luồng SSE `/energy/stream` không có UI. |
| Hóa đơn, tổng quan, thống kê, thiết bị (04) | `/billing/current`, `/billing/history`, `/billing/forecast`, `/billing/devices/forecast` | Kỳ, bậc, lịch sử và dự báo. |
| Kế hoạch, cảnh báo, thống kê (05) | `/insights/plans*`, `/insights/alerts*`, `/insights/watches*`, `/insights/cohort`, `/expected` | Kế hoạch, tiến độ, lịch sử, cảnh báo, watch, so sánh hộ và điện kỳ vọng. Dấu `*` gom các route con. |
| Cài đặt thông báo, cảnh báo (06) | `/users/me/preferences`, `/users/me/consents/email`, `/notifications`, `/notifications/devices`, `/notifications/{id}/read`, `/notifications/read-all`, `/notifications/test` | Web quản lý quyền gửi thư. Android đăng ký thiết bị và hiển thị danh sách thông báo với trạng thái đọc. |
| Trang và panel Wappi (07) | `/copilot/chat`, `/copilot/conversations*`, `/copilot/messages/{message_id}/feedback`, `/copilot/voice/*` | Dashboard có bảy route handler dưới `/api/copilot` cho chat SSE, consent, hội thoại và giọng nói. Một consent `wappi` bao cả chat và giọng nói. Mỗi người có hạn 60 lượt giọng nói mỗi phút. |
| Kết quả truy vấn trong Wappi (08) | `/text2sql/chat`, `/text2sql/chat/stream`, catalog và API quản trị | Copilot gọi Text2SQL qua service và Wappi hiển thị bảng hoặc biểu đồ. Các route quản trị, ingestion và validate không có UI. |
| Landing, pháp lý, 404 (09) | `GET /robots.txt`, `GET /sitemap.xml` | Next.js sinh metadata cho crawler. Trang công khai, FAQ và Wappi mẫu dựng từ dữ liệu cục bộ. |
