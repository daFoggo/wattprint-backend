# Luồng nghiệp vụ WattPrint

Web và ứng dụng Android dùng cùng cổng Envoy, vai trò và quyền theo hộ. Android đăng nhập qua Keycloak PKCE hoặc vào nhà demo với tư cách khách. [Bảng quy tắc và mã lỗi](../soa/requirement-map.md).

Quy ước: **B** là luồng backend (B1 đến B25), **C** là luồng client (C1 đến C15). Trong bảng, đường dẫn có tiền tố `web:` nằm trong repo wattprint-nextjs, `expo:` trong wattprint-expo.

## Tác nhân và luồng

![Khách xem landing trên web. Web và Android đăng nhập Keycloak hoặc vào nhà demo qua Envoy](diagrams/ba-flows-access.svg)

*Hình 1. Truy cập: khách và người dùng.*

![Bốn màn hình trên web và Android gọi bốn luồng backend: bảng điều khiển, hóa đơn, cảnh báo và chat Wappi](diagrams/ba-flows-member-views.svg)

*Hình 2. Thành viên và người xem.*

![Chủ nhà chia sẻ nhà, người dùng xóa tài khoản, job hệ thống nạp số đo, chạy NILM và cảnh báo, người vận hành quản trị text2sql](diagrams/ba-flows-owner-system.svg)

*Hình 3. Chủ nhà, xóa tài khoản và việc nền.*

## Luồng backend

| # | Luồng | Kích hoạt | Nguồn |
|---|---|---|---|
| B1 | Đăng nhập, tạo hồ sơ lần đầu | gọi API với token Keycloak | `services/account/account_service/dependencies.py:55-67` |
| B2 | Khách demo | Web gọi `POST /demo/homes/{key}/guest` qua máy chủ Next. Android gọi `POST /demo/homes/{key}/guest/mobile` | `services/account/account_service/services/demo.py:305` |
| B3 | Tài khoản thật xem nhà demo | `POST /demo/homes/{key}/view` | `services/account/account_service/services/demo.py:108` |
| B4 | Số đo vào | container `replay` mỗi 5 giây (nhà demo) | `services/core/scripts/replay_refit.py`, `services/core/app/modules/ops/services/ingest.py:87` |
| B5 | Tách điện năng theo thiết bị (NILM) | worker `nilm` mỗi 60 giây | `services/core/app/modules/nilm/worker.py:21-58` |
| B6 | Bảng điều khiển trực tiếp | `/energy/overview`, `/series`, `/stream` | `services/core/app/modules/energy/routes/dashboard.py:25` |
| B7 | Hóa đơn, dự báo, bậc giá | `/billing/*`, job `bills` và `forecasts` | `services/core/app/modules/billing/services/bill.py`, `services/core/app/modules/insight/worker.py:32,35` |
| B8 | Cảnh báo bất thường | job `alerts` mỗi 5 phút | `services/core/app/modules/insight/worker.py:37` |
| B9 | Phản hồi cảnh báo | `PATCH /alerts/{id}`, `POST /alerts/{id}/feedback` | `services/core/app/modules/insight/routes/alerts.py:61,74` |
| B10 | Watch (ngưỡng của người dùng) | `POST /insights/watches` hoặc thẻ hành động Wappi (`create_watch`, `cancel_watch`) | `services/core/app/modules/insight/routes/watches.py:29` |
| B11 | Kế hoạch tiết kiệm | `POST /insights/plans` hoặc thẻ hành động Wappi (`start_plan`, `stop_plan`); nhắc giữa kỳ qua `energy.plan.checkin` | `services/core/app/modules/insight/routes/plans.py:34` |
| B12 | So sánh với nhà tương tự | `GET /insights/cohort` | `services/core/app/modules/insight/worker.py:36` |
| B13 | Chat và thao tác Wappi | `POST /copilot/chat`, `/copilot/actions/{id}/{confirm,cancel,undo,events}`, `POST /copilot/voice/classify-reply`, đề xuất chủ động khi watch tiền điện nổ | `services/copilot/copilot_service/routes/copilot.py:44`, `services/copilot/copilot_service/services/actions.py` |
| B14 | Câu hỏi dữ liệu tự do | công cụ `query_data` | `services/copilot/copilot_service/services/tools.py:143` |
| B15 | Tra cứu văn bản pháp luật | công cụ `search_documents` | `services/copilot/copilot_service/services/tools.py:221` |
| B16 | Quản lý hội thoại, chấm điểm câu trả lời | `/copilot/conversations` | `services/copilot/copilot_service/routes/copilot.py:74-131` |
| B17 | Đồng ý và minh bạch dữ liệu gửi ra ngoài | `PUT /users/me/consents/{purpose}`, `GET /users/me/outbound` | `libs/wattprint_common/wattprint_common/outbound.py` |
| B18 | Chia sẻ nhà bằng mã mời | `POST /homes/current/invites`, `POST /homes/invites/accept` | `services/account/account_service/services/members.py:46-115` |
| B19 | Quyền riêng tư: mức chi tiết, xóa lịch sử | `GET /homes/current/privacy`, `DELETE /homes/current/history` | `services/core/app/modules/home/services/home.py:67-108` |
| B20 | Xóa tài khoản | `DELETE /users/me` sau step-up | `services/account/account_service/services/account.py:49-233` |
| B21 | Thời tiết | `GET /energy/weather` | `services/core/app/modules/energy/services/weather.py` |
| B22 | Cảnh báo vận hành tới người bảo trì | job `nilm_lag`, đánh giá kém câu trả lời | `services/core/app/modules/insight/worker.py:41`, `services/notification/notification_service/services/consumers.py`, `sender.py` |
| B23 | Quản trị text2sql | Người vận hành gọi API trong mạng nội bộ | `services/text2sql/text2sql_service/main.py:44-51` |
| B24 | Cài đặt tài khoản | `account` gọi Keycloak Admin API. Thao tác nhạy cảm cần step-up. | `services/account/account_service/routes/account.py` |
| B25 | Thông báo Android | Đăng ký token FCM, nhận cảnh báo, nhắc giữa kỳ kế hoạch (`plan_checkin`), đề xuất Wappi (`copilot.proposal.ready`), đọc và đánh dấu đã đọc | `services/notification/notification_service/routes/notification.py` |

## Luồng client và luồng backend tương ứng

| Luồng client | Tác nhân | Luồng backend | Ghi chú | Nguồn client |
|---|---|---|---|---|
| C1 Landing, nút kêu gọi | khách vãng lai | không có | nội dung tĩnh | `web:apps/web/app/[locale]/page.tsx` |
| C2 Đăng nhập Google hoặc email | người dùng | B1 | | `web:apps/dashboard/features/auth/actions.ts:46,50` |
| C3 Xem nhà demo bằng khách | khách vãng lai | B2 | | `web:apps/dashboard/features/auth/actions.ts:58` |
| C4 Xem demo từ tài khoản thật | người dùng | B3 | thành viên thật bị từ chối (409 `demo_not_for_members`) | `web:apps/dashboard/features/auth/actions.ts:82` |
| C5 Tổng quan, thống kê, thiết bị | owner, member, viewer | B6, B5, B8, B12, B21 | member mức daily chỉ thấy bucket ngày | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/page.tsx` |
| C6 Hóa đơn, dự báo | owner, member, viewer | B7 | | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/bill/page.tsx` |
| C7 Cảnh báo, watch | owner, member | B8, B9, B10 | viewer chỉ đọc (403 `home_read_only`) | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/alerts/page.tsx` |
| C8 Kế hoạch tiết kiệm | owner, member | B11 | viewer cũng tạo được kế hoạch của riêng mình | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/plan/page.tsx` |
| C9 Wappi | owner, member, viewer | B13 đến B17 | Giọng nói qua OpenRouter với ElevenLabs dự phòng cho phần đọc. Chat văn bản vẫn dùng được khi giọng nói trả 503. Wappi đề xuất thẻ hành động (watch, kế hoạch tiết kiệm, phản hồi cảnh báo, tùy chọn thông báo, lệnh giao diện), hỗ trợ xác nhận bằng chạm hoặc giọng nói và hoàn tác; vai trò `viewer` nhận thông báo chỉ đọc. | `web:apps/dashboard/features/copilot/actions.ts:34` |
| C10 Cài đặt nhà, tùy chọn | owner | `GET,PATCH /homes/current`, `/users/me/preferences` | | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/settings/page.tsx` |
| C11 Quyền riêng tư, thành viên | owner, member | B17, B18, B19 | | `web:apps/dashboard/app/[locale]/(dashboard)/(pages)/dashboard/settings/privacy/page.tsx` |
| C12 Xóa tài khoản | người dùng | B20 | còn thành viên thì bị từ chối (409 `home_has_members`) | `web:apps/dashboard/features/auth/actions.ts:110` |
| C13 Đăng xuất, hết phiên | người dùng | B1 | | `web:apps/dashboard/features/auth/actions.ts:133`, `web:apps/dashboard/app/auth/expired/route.ts` |
| C14 Android: đăng nhập, demo và tài khoản | Người dùng, khách | B1, B2, B24 | Đăng nhập PKCE hoặc vào nhà demo. Cài đặt đổi tên, phiên, email, mật khẩu, Google và xác thực hai lớp. | `expo:src/lib/auth-client.ts`, `expo:src/screens/settings/account.tsx` |
| C15 Android: các màn hình theo hộ và danh sách thông báo | `owner`, `member`, `viewer` | B5 đến B17, B25 | Tổng quan, tiền điện, thiết bị, thống kê, cảnh báo, theo dõi, kế hoạch và Wappi (gồm thẻ hành động và xác nhận bằng giọng nói) dùng API production. Android nhận FCM cho cảnh báo, nhắc giữa kỳ kế hoạch và đề xuất Wappi, xem trạng thái đọc và mở thẳng hội thoại. | `expo:src/screens/now/index.tsx`, `expo:src/features/notifications/api.ts` |
| (không có giao diện) | job hệ thống, vận hành | B4, B5, B22, B23 | | bảng backend |

## Ba luồng khó

### B13: chat Wappi

![Một lượt chat Wappi: copilot kiểm tra đồng ý và lưu câu hỏi, gọi LLM song song với bộ lọc, lặp tối đa 4 vòng gọi công cụ rồi stream câu trả lời](diagrams/ba-b13-wappi-chat.svg)

*Hình 4. B13, một lượt chat Wappi.*

Nguồn: `services/copilot/copilot_service/routes/copilot.py:44-72`, `services/copilot/copilot_service/services/chat.py:26,309`, `services/copilot/copilot_service/services/tools.py:143`, `services/copilot/copilot_service/services/actions.py`. Guard hỏng thì câu hỏi vẫn đi qua; text2sql lỗi thì công cụ trả về lỗi và câu chat vẫn là 200. Khi client gửi năng lực `actions_v1`, công cụ ghi chạy thử (dry-run) và lưu thẻ đề xuất vào bảng `ai.ai_action` để người dùng xác nhận, hủy hoặc hoàn tác qua chạm hoặc giọng nói (`POST /copilot/voice/classify-reply`), đồng thời nhận kết quả chạy lâu qua SSE `GET /copilot/actions/{id}/events`.

### B18: chia sẻ nhà

![Chia sẻ nhà: chủ nhà tạo mã, thành viên nhập mã và vào nhà, bị từ chối nếu quá 10 lần mỗi 15 phút, mã sai hoặc đã có nhà](diagrams/ba-b18-home-share.svg)

*Hình 5. B18, chia sẻ nhà bằng mã mời.*

Nguồn: `services/account/account_service/services/members.py:37-115`.

### B20: xóa tài khoản

![Xóa tài khoản: kiểm tra step-up và quyền của chủ nhà, ngược lại saga khóa tài khoản, xóa lần lượt ở energy, copilot, notification rồi Keycloak, trả 204, hoặc 202 nếu chưa xong](diagrams/ba-b20-account-delete.svg)

*Hình 6. B20, xóa tài khoản.*

Nguồn: `services/account/account_service/services/account.py`. Dữ liệu ở các service xóa trước, user Keycloak sau. Xong trong 8 giây thì 204, chưa thì 202 kèm `saga_id` và vòng quét làm nốt; energy từ chối thì mở lại tài khoản và trả 503.

## Quy tắc nghiệp vụ

| Quy tắc | Ảnh hưởng tới | Luồng |
|---|---|---|
| Một người một nhà | thành viên mới | B18, B3 |
| Viewer chỉ đọc | khách demo | B9, B10, B13 |
| Thành viên mức daily chỉ thấy số liệu theo ngày | member | B6, B13 |
| Chủ nhà mới sửa nhà, mời, xóa lịch sử | owner | B18, B19 |
| Mã mời 7 ngày, 10 lần thử mỗi 15 phút | thành viên mới | B18 |
| Chủ nhà còn thành viên không xóa được tài khoản | owner | B20 |
| Khách demo 24 giờ, tối đa 500 | khách vãng lai | B2 |
| Tài khoản thật đã là thành viên không chuyển sang nhà demo | người dùng | B3 |
| Đồng ý trước khi gửi dữ liệu cho AI | mọi người dùng Wappi | B13, B17 |

## Khoảng trống

| Khoảng trống | Bằng chứng |
|---|---|
| Không có endpoint tạo nhà, gắn công tơ hay nhận số đo thật. Nhà chỉ có từ `services/core/scripts/seed_demo_homes.py`; số đo duy nhất là `replay` phát lại REFIT. Luồng "đăng ký nhà mới" là chưa làm | `/openapi.json` chỉ có `GET,PATCH /homes/current` và nhóm `/demo`, không có `POST /homes` |
