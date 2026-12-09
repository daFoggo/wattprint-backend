# 00. Tổng quan nghiệp vụ WattPrint

## Mục lục

| Nhóm | Phạm vi | Decorator FastAPI |
|---|---|---:|
| [01. Tài khoản, xác thực và quyền riêng tư](../01-tai-khoan-xac-thuc/README.md) | OIDC, Keycloak, demo, hồ sơ, consent, xuất và xóa tài khoản | 15 |
| [02. Hộ gia đình](../02-ho-gia-dinh/README.md) | Hồ sơ hộ, thành viên, mã mời, quyền dữ liệu và xóa lịch sử hộ | 14 |
| [03. Năng lượng và thiết bị](../03-nang-luong-thiet-bi/README.md) | Tổng quan, chuỗi công tơ, thiết bị, thời tiết, NILM và API nội bộ của Core | 13 |
| [04. Hóa đơn tiền điện](../04-hoa-don-tien-dien/README.md) | Kỳ hiện tại, biểu giá, lịch sử, dự báo hộ và thiết bị | 4 |
| [05. Kế hoạch và cảnh báo](../05-ke-hoach-canh-bao/README.md) | Kế hoạch, cảnh báo, watch, nhóm hộ so sánh và điện kỳ vọng | 16 |
| [06. Thông báo](../06-thong-bao/README.md) | Tùy chọn email, thư cảnh báo, tóm tắt tuần và Telegram vận hành | 7 |
| [07. Trợ lý Copilot](../07-tro-ly-copilot/README.md) | Wappi, hội thoại, công cụ, đánh giá, widget và giọng nói | 12 |
| [08. Text2SQL](../08-text2sql/README.md) | Quản trị nguồn, siêu dữ liệu, chỉ mục và truy vấn phân tích | 64 |
| [09. Công khai và landing](../09-cong-khai-landing/README.md) | Giới thiệu, bản thử Wappi, pháp lý và metadata | 0 |
| **Tổng** | Authz dùng 7 phương thức trong 1 decorator. Healthcheck cùng đường dẫn được đếm theo từng service. | **145** |

## Bản đồ route

Dashboard có 18 `page.tsx` (không tính 14 trang breadcrumb của slot `@crumbs`), 5 `layout.tsx`, 10 `route.ts` và `robots.ts`. Web có 4 `page.tsx`, 1 `layout.tsx`, `robots.ts` và `sitemap.ts`. Hai file `not-found.tsx` thuộc trạng thái 404 của từng zone. Các URL trang dưới đây dùng tiếng Việt không tiền tố. Thêm `/en` trước URL để dùng tiếng Anh. Các handler Dashboard trong bảng API giữ nguyên URL. [Dashboard app](../../../../wattprint-nextjs/apps/dashboard/app) · [Web app](../../../../wattprint-nextjs/apps/web/app) · [Locale](../../../../wattprint-nextjs/apps/dashboard/i18n/routing.ts) · [Cấu hình multi-zone](../../../../wattprint-nextjs/apps/web/next.config.ts)

| Zone | Route trang | Màn và điều hướng |
|---|---|---|
| Web | `/`, `/privacy`, `/terms`, `/[...rest]` | 09-MH-01–04. Landing dẫn tới đăng nhập. Catch-all dẫn về landing. |
| Dashboard | `/`, `/sign-in`, `/[...rest]` | 01-MH-09, 01-MH-01, 01-MH-10. Gốc riêng của zone chuyển tới Dashboard. Sign-in mở Keycloak theo Google hoặc email, hoặc tạo khách demo. |
| Dashboard | `/dashboard`, `/dashboard/statistics`, `/dashboard/devices`, `/dashboard/devices/[id]` | 03-MH-01–04. Tổng quan dẫn đến thiết bị, hóa đơn hoặc cài đặt. Danh sách thiết bị dẫn đến chi tiết, kế hoạch và theo dõi. |
| Dashboard | `/dashboard/bill` | 04-MH-01. Hóa đơn dẫn đến kế hoạch. Lịch sử kỳ dẫn đến thống kê. |
| Dashboard | `/dashboard/plan`, `/dashboard/plan/history`, `/dashboard/plan/[id]`, `/dashboard/alerts` | 05-MH-01–04. Kế hoạch dẫn đến lịch sử và bản ghi. Cảnh báo dẫn đến thiết bị hoặc cài đặt thông báo. |
| Dashboard | `/dashboard/settings`, `/dashboard/settings/account`, `/dashboard/settings/notifications`, `/dashboard/settings/privacy`, `/dashboard/settings/members` | 02-MH-01, 01-MH-02, 06-MH-01, 01-MH-03, 02-MH-02 và 02-MH-03. Bốn tab cài đặt dùng chung layout. Trang thành viên chỉ dành cho chủ nhà, tab Nhà dẫn tới đó. |
| Dashboard | `/dashboard/copilot` và panel Wappi trên các trang Dashboard | 07-MH-01. Panel mở trang Copilot và giữ hội thoại hiện tại. |
| Keycloak | `login.ftl`, `register.ftl`, `login-reset-password.ftl` | 01-MH-04–06. Các bước xác minh email, đổi thông tin tài khoản, đặt lại mật khẩu và OTP tiếp tục qua trang mặc định của Keycloak. |
| Expo | `/sign-in`, `/` (Bây giờ), `/stats`, `/devices`, `/money`, `/wappi`, `/settings` và các trang con `account`, `home`, `notifications`, `privacy`, 404 | Hồ sơ, hộ, quyền riêng tư, thông báo và tab Bây giờ lấy dữ liệu thật. Ba tab Thống kê, Thiết bị, Tiền là màn "sắp có". Wappi chạy fixture. [Route Expo](../../../../wattprint-expo/src/app) |

Proxy đưa khách chưa đăng nhập từ `/dashboard/*` về `/sign-in`. Sau khi có phiên, quyền người dùng và quyền hộ quyết định nội dung. Nhiều trang Dashboard hiển thị `NoHome` để nhập mã mời hoặc xem demo khi thiếu hộ. [Proxy](../../../../wattprint-nextjs/apps/dashboard/proxy.ts) · [DAL](../../../../wattprint-nextjs/apps/dashboard/lib/dal.ts) · [NoHome](../../../../wattprint-nextjs/apps/dashboard/app/%5Blocale%5D/%28dashboard%29/_components/no-home.tsx)

## Ma trận API và màn

Các đường dẫn FastAPI dưới đây lược tiền tố `/api/v1`. Xem từng nhóm để tra phương thức, quyền, handler và API nội bộ.

| Màn | API hoặc handler chính | Dữ liệu và thao tác |
|---|---|---|
| Đăng nhập, demo, tài khoản, quyền riêng tư (01) | Keycloak OIDC, `/demo/homes`, `/demo/homes/{key}/guest`, `/demo/homes/{key}/view`, `/demo/homes/{key}/guest/mobile`, `/demo/guest/refresh`, `/demo/guest/logout`, `/users/me`, `/users/me/consents`, `/users/me/consents/{purpose}`, `/users/me/outbound` | `GET /auth/callback`, `GET /auth/expired` và `GET /dashboard/settings/privacy/export` thuộc Dashboard. `DELETE /users/me` khởi động xóa xuyên service. |
| Cài đặt hộ, thành viên, NoHome, quyền riêng tư của hộ (02) | `/homes/current`, `/homes/provinces`, `/homes/current/members`, `/homes/current/members/{user_id}`, `/homes/current/membership`, `/homes/current/invites`, `/homes/invites/accept`, `/homes/current/privacy`, `/homes/current/history` | Đọc và sửa hộ, mời và nhập mã, quản lý quyền, rời hộ, xem lưu giữ và xóa lịch sử. |
| Tổng quan, thống kê, thiết bị (03) | `/energy/overview`, `/energy/series`, `/energy/devices`, `/energy/devices/{device_id}`, `/energy/activity`, `/energy/weather` | Công tơ, điện theo thiết bị và quyền theo giờ hoặc ngày. `/energy/stream` có SSE và hiện chưa có màn gọi trực tiếp. |
| Hóa đơn, tổng quan, thống kê, thiết bị (04) | `/billing/current`, `/billing/history`, `/billing/forecast`, `/billing/devices/forecast` | Kỳ, bậc, lịch sử và dự báo. |
| Kế hoạch, cảnh báo, thống kê (05) | `/insights/plans*`, `/insights/alerts*`, `/insights/watches*`, `/insights/cohort`, `/expected` | Kế hoạch, số đo tiến độ, lịch sử, cảnh báo, watch, so sánh hộ và điện kỳ vọng. Dấu `*` gom các route con. |
| Cài đặt thông báo, cảnh báo (06) | `/users/me/preferences`, `/users/me/consents/email` | Quyền gửi và ba lựa chọn nội dung. `/notifications` và `/notifications/test` chưa có caller UI. |
| Trang và panel Wappi (07) | `/copilot/chat`, `/copilot/conversations*`, `/copilot/messages/{message_id}/feedback`, `/copilot/voice/*` | Dashboard có bảy handler dưới `/api/copilot`: chat SSE, đọc consent, danh sách và xóa hội thoại, `voice/transcribe` (WAV lên, chữ về), `voice/speak` (đọc từng câu khi câu trả lời còn đang viết) và `voice/speech` (đọc câu trả lời đã lưu). Một consent `wappi` bao cả chat lẫn giọng nói, hạn 60 lượt giọng nói mỗi phút mỗi người. Chế độ giọng nói rảnh tay chạy liên tục trên Dashboard. |
| Kết quả truy vấn trong Wappi (08) | `/text2sql/chat`, `/text2sql/chat/stream`, catalog và API quản trị | Copilot gọi Text2SQL qua service. Wappi hiển thị bảng hoặc biểu đồ từ kết quả. Các route quản trị, ingestion và validate không có màn riêng. |
| Landing, pháp lý, 404 (09) | `GET /robots.txt`, `GET /sitemap.xml` | Next.js sinh metadata cho crawler. Trang công khai, FAQ và Wappi mẫu dựng từ dữ liệu cục bộ. |

## Hiện trạng Expo

Expo là một client của cùng các API. Phần chưa nối API được ghi rõ là giả lập, không tính vào nghiệp vụ đã có. [Route Expo](../../../../wattprint-expo/src/app)

| Nhóm | Nối API thật | Còn giả lập hoặc chưa có |
|---|---|---|
| Đăng nhập, tài khoản (01) | Google, email qua Keycloak, guest demo, hồ sơ, hành động Keycloak, xóa tài khoản | Chưa có đăng ký push |
| Hộ và quyền riêng tư (02, 01) | Hộ hiện tại, thành viên, mã mời, tỉnh, nhà demo, consent, mức Wappi, log gửi ra ngoài, xóa lịch sử, xuất dữ liệu | Không có |
| Năng lượng, thiết bị, hóa đơn (03, 04) | Tab Bây giờ đọc hộ, kỳ hóa đơn, lịch sử, dự báo và thiết bị | Thống kê, Thiết bị, Tiền là màn "sắp có". Chưa có chi tiết thiết bị, thời tiết, SSE |
| Kế hoạch, cảnh báo, Wappi (05, 07) | Không | Kế hoạch, cảnh báo, chat Wappi và widget chạy bằng fixture, không có giọng nói |
| Thông báo (06) | Tùy chọn email và consent email | Chưa có push |
| Landing, Text2SQL (08, 09) | Không | Thuộc web hoặc service riêng |
Kiểm kê đối chiếu mã nguồn trên máy làm việc. Hành vi của realm, các service đang chạy và Expo trên thiết bị cần kiểm thử riêng.

