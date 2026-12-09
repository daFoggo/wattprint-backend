# Chương 2. Bài toán và quy tắc nghiệp vụ

Chương này trình bày bài toán thực tế mà WattPrint giải quyết, phân loại các nhóm người dùng, đặc tả mười quy tắc nghiệp vụ kèm mã lỗi thực thi trong mã nguồn và mô tả luồng xử lý chính của hệ thống.

## 2.1. Bài toán thực tế và phạm vi hệ thống

Đáp ứng M1.

Hộ gia đình tại Việt Nam thường chỉ biết tổng tiền điện khi nhận hóa đơn cuối tháng theo biểu giá sinh hoạt sáu bậc lũy tiến. Công tơ tổng không cho biết thiết bị nào đang tiêu thụ nhiều điện, thời điểm nào công suất tăng bất thường hoặc gia đình sắp bước sang bậc giá cao hơn. WattPrint giải quyết bài toán này bằng cách tiếp nhận chuỗi số đo công suất từ công tơ tổng, tách tải theo từng thiết bị không cần gắn thêm cảm biến (Non-Intrusive Load Monitoring, viết tắt là NILM), ước tính hóa đơn theo chu kỳ, phát hiện bất thường và hỗ trợ hỏi đáp dữ liệu bằng ngôn ngữ tự nhiên qua trợ lý Wappi.

Hệ thống phía sau gồm năm dịch vụ độc lập (`account`, `energy`, `copilot`, `notification`, `text2sql`) đứng sau cổng vào Envoy. Người dùng tương tác qua hai ứng dụng khách: ứng dụng web xây dựng bằng Next.js (`wattprint-nextjs`) đóng vai trò BFF gọi API qua máy chủ, và ứng dụng di động xây dựng bằng Expo (`wattprint-expo`) gọi trực tiếp tới Envoy.

Để đảm bảo tính trung thực của báo cáo, hai giới hạn phạm vi hiện tại được ghi nhận rõ:

- Dữ liệu công tơ hiện là dữ liệu mô phỏng phát lại từ tập dữ liệu công khai REFIT House 2 (`services/core/scripts/replay_refit.py:1`). Hệ thống chưa có endpoint tạo hộ gia đình mới, gắn công tơ vật lý hay nhận số đo từ thiết bị thật (`docs/course/ba/business-flows.md:115`). Toàn bộ dữ liệu 240 cảnh báo và 240 tin nhắn Wappi dùng cho kiểm thử hiệu năng danh sách dài cũng là dữ liệu mô phỏng sinh từ script seed (`services/core/scripts/seed_alerts_demo.py`, `services/copilot/scripts/seed_chat_demo.py`).
- Ứng dụng di động Expo nằm trong kiến trúc chung của hệ thống nhưng đã dừng mở rộng phạm vi kiểm thử. Ứng dụng này gọi API thật cho bảy miền gồm xác thực, hồ sơ, hộ gia đình, quyền riêng tư, thông báo, hóa đơn và danh sách thiết bị (`wattprint-expo/docs/course/README.md`). Năm phần còn lại gồm chi tiết thiết bị, thống kê điện năng, cảnh báo, kế hoạch tiết kiệm và chat Wappi vẫn dùng dữ liệu giả, và ứng dụng chưa được chạy kiểm thử trên điện thoại thật.

## 2.2. Nhóm người dùng và quyền hạn

Đáp ứng M1.

WattPrint phân tách quyền truy cập theo hai chiều: vai trò trong hộ gia đình (`owner`, `member`, `viewer`) và mức độ chi tiết dữ liệu được phép xem (`full` hoặc `daily`). Hai thuộc tính này được lưu trong bảng `tb_home_member` của dịch vụ `account` (`services/account/alembic/versions/20261203_7c4e2a91b6d3_initial.py:30-37`). Mỗi khi người dùng gửi yêu cầu đã đăng nhập, Envoy gọi `account` qua `ext_authz` để gắn các header `X-Home-Role` và `X-Home-Detail` trước khi chuyển tiếp yêu cầu tới dịch vụ đích (`envoy/envoy.yaml:91-100`).

*Bảng 2.1. Phân loại nhóm người dùng, quyền hạn và kênh tương tác trong WattPrint.*

| Nhóm người dùng | Vai trò và mức dữ liệu | Hành động được phép | Giới hạn chính | Nguồn kiểm tra |
|---|---|---|---|---|
| Chủ nhà (`owner`) | `owner`, mức `full` | Xem toàn bộ số liệu trực tiếp, hóa đơn, thiết bị; sửa thông tin nhà; tạo mã mời; đổi mức chi tiết hoặc xóa thành viên; xóa lịch sử đo; quản lý cảnh báo, ngưỡng theo dõi (`watch`) và kế hoạch tiết kiệm; chat Wappi | Không thể xóa tài khoản khi nhà còn thành viên khác; không thể mời thành viên hoặc xóa lịch sử trên nhà demo | `services/account/account_service/services/members.py:41-54`, `services/core/app/modules/home/services/home.py:87-90` |
| Thành viên đầy đủ (`member full`) | `member`, mức `full` | Xem số liệu theo giờ và thời gian thực (SSE); xem hóa đơn, thiết bị; phản hồi cảnh báo; tạo `watch` và kế hoạch tiết kiệm; chat Wappi; tự rời nhà | Không sửa thông tin nhà, không mời hoặc xóa thành viên khác, không xóa lịch sử đo của nhà | `services/core/app/modules/home/dependencies.py:47-64`, `docs/course/ba/business-flows.md:57-63` |
| Thành viên theo ngày (`member daily`) | `member`, mức `daily` | Xem tổng hợp theo ngày, hóa đơn, kế hoạch tiết kiệm; chat Wappi ở phạm vi tổng hợp ngày; tự rời nhà | Không xem được chuỗi công suất theo giờ, luồng trực tiếp SSE hay truy vấn bảng `_1h` trong `text2sql`; email cảnh báo chỉ nhận bản tóm tắt chung | `services/core/app/modules/home/dependencies.py:57-61`, `docs/system/architecture/target.md:143,187` |
| Khách xem demo (`viewer`) | `viewer`, mức `full` | Xem tổng quan, thiết bị, hóa đơn, dự báo của nhà demo; tạo kế hoạch tiết kiệm riêng; hỏi trợ lý Wappi sau khi cấp đồng ý | Chỉ đọc đối với trạng thái chung của nhà (không sửa nhà, không phản hồi cảnh báo, không tạo hoặc hủy `watch`); không nhận mã mời vào nhà thật; tài khoản khách tự hết hạn sau 24 giờ | `services/core/app/modules/home/dependencies.py:47-51`, `services/account/account_service/services/demo.py:48,111-137` |
| Vận hành và tiến trình nền | Hệ thống, `X-Service-Key` | `replay` nạp số đo mỗi 5 giây; `nilm` tách tải mỗi 60 giây; `insight` chạy cảnh báo mỗi 5 phút; `text2sql-worker` đồng bộ bản đọc; vận hành quản trị `text2sql` qua loopback cổng `21101` và nhận cảnh báo Telegram khi NILM trễ hoặc Wappi bị đánh giá xấu | Không đi qua luồng đăng nhập người dùng cuối; các đường dẫn `/api/v1/internal/*` bị Envoy chặn bằng mã 404 | `envoy/envoy.yaml:160-161`, `docs/course/ba/business-flows.md:28-36,46-47` |

Chạy lại kiểm tra danh sách vai trò và ràng buộc bảng `tb_home_member`: `rg -n "ck_home_member_role|ck_home_member_detail" services/account/alembic/versions`.

## 2.3. Mười quy tắc nghiệp vụ và mã lỗi

Đáp ứng M1.

Đề bài yêu cầu tối thiểu năm quy tắc nghiệp vụ. WattPrint cài đặt và kiểm thử mười quy tắc nghiệp vụ cốt lõi, phân bổ trên ba dịch vụ `account`, `energy` và `copilot`. Mọi vi phạm nghiệp vụ đều trả về mã HTTP `4xx` (trừ trường hợp hết sức chứa khách demo trả `503`) kèm thân JSON thống nhất dạng `{"detail": "...", "code": "<mã_lỗi>"}` (`libs/wattprint_common/wattprint_common/exceptions.py`).

*Bảng 2.2. Mười quy tắc nghiệp vụ, mã HTTP, mã lỗi và vị trí thực thi trong mã nguồn.*

| STT | Quy tắc nghiệp vụ | HTTP và mã `code` | Dịch vụ thực thi | Đường dẫn nguồn |
|---|---|---|---|---|
| 1 | Mỗi tài khoản chỉ thuộc tối đa một hộ gia đình tại một thời điểm (khóa duy nhất `uq_home_member_user_id`); riêng `viewer` nhà demo được chuyển sang nhà mới khi nhận lời mời | `409 already_has_home` | `account` | `services/account/alembic/versions/20261203_7c4e2a91b6d3_initial.py:34`, `services/account/account_service/services/members.py:100-112` |
| 2 | Người xem demo (`viewer`) chỉ có quyền đọc, không được thay đổi trạng thái chung của hộ gia đình (cảnh báo, ngưỡng theo dõi, danh sách thành viên) | `403 home_read_only` | `energy`, `account` | `services/core/app/modules/home/dependencies.py:47-51`, `services/account/account_service/services/members.py:119-120` |
| 3 | Thành viên ở mức quyền riêng tư `daily` không được xem chuỗi công suất mịn hơn một ngày (theo giờ hoặc luồng trực tiếp) | `403 detail_restricted` | `energy` | `services/core/app/modules/home/dependencies.py:57-61` |
| 4 | Chỉ chủ nhà (`owner`) mới được tạo mã mời, đổi mức chi tiết thành viên, sửa hồ sơ nhà và xóa lịch sử đo; nhà demo không nhận thêm thành viên và không cho xóa lịch sử | `403 home_owner_required`, `403 demo_home_read_only` | `account`, `energy` | `services/account/account_service/services/members.py:41-49`, `services/core/app/modules/home/services/home.py:87-90` |
| 5 | Mã mời vào nhà có hiệu lực 7 ngày và dùng một lần; mỗi tài khoản thử tối đa 10 lần trong 15 phút; tài khoản khách demo không được nhận mã mời | `404 invite_invalid`, `429 invite_rate_limited`, `403 guest_cannot_join` | `account` | `services/account/account_service/services/members.py:31-32,59-67,87-98` |
| 6 | Chủ nhà không thể xóa tài khoản khi hộ gia đình vẫn còn thành viên khác nhằm tránh nhà mồ côi dữ liệu | `409 home_has_members` | `account` | `services/account/account_service/services/account.py:62-76` |
| 7 | Tài khoản khách demo tồn tại 24 giờ, tối đa 500 khách hoạt động cùng lúc (kênh di động tối đa 100), tốc độ tạo tối đa 20 khách mỗi phút toàn hệ thống và 5 khách mỗi phút theo từng khách truy cập; kênh web phải gửi đúng khóa bí mật | `503 demo_full`, `429 demo_rate_limited`, `403 demo_forbidden` | `account` | `services/account/account_service/services/demo.py:48-53,60-74,315-335` |
| 8 | Tài khoản thật đã là chủ nhà hoặc thành viên của một hộ gia đình không được chuyển sang chế độ xem nhà demo | `409 demo_not_for_members` | `account` | `services/account/account_service/services/demo.py:124-135` |
| 9 | Người dùng phải cấp đồng ý (`consent`) theo phiên bản hiện hành trước khi dữ liệu hộ gia đình được gửi ra dịch vụ AI bên ngoài khi bật cờ `CONSENT_ENFORCED` | `403 consent_required` | `copilot`, `wattprint_common` | `libs/wattprint_common/wattprint_common/outbound.py:83-86`, `services/copilot/copilot_service/routes/copilot.py:58` |
| 10 | Mỗi người dùng chỉ được gửi tối đa 20 câu hỏi tới trợ lý Wappi trong một phút trên toàn bộ các hội thoại của mình | `429 copilot_rate_limited` | `copilot` | `services/copilot/copilot_service/services/conversations.py:15,35-46` |

Ba điểm thiết kế đáng chú ý khi cài đặt mười quy tắc trên:

- Chống tranh chấp đồng thời giữa quy tắc 5 và quy tắc 6 bằng khóa giao dịch PostgreSQL. Cả hàm nhận lời mời (`members.py:75-77`) và hàm khởi tạo saga xóa tài khoản (`account.py:66-69`) đều lấy cùng một khóa `pg_advisory_xact_lock` theo `home_id`. Nhờ đó, một thành viên mới không thể lọt vào nhà đúng thời điểm chủ nhà đang đếm số thành viên để xóa tài khoản; nếu saga xóa đã mở, lời mời bị từ chối với mã `409 home_closing` (`members.py:78-85`).
- Thao tác dùng mã mời và chuyển nhà demo được viết bằng một câu lệnh SQL nguyên tử (`UPDATE ... RETURNING` ở `members.py:87-96`, `INSERT ... ON CONFLICT DO UPDATE WHERE role = 'viewer'` ở `members.py:100-109` và `demo.py:124-133`). Cách làm này ngăn hai yêu cầu gửi song song cùng tiêu thụ một mã mời hoặc ghi đè vai trò thành viên thật.
- Cờ `CONSENT_ENFORCED` mặc định là `false` trong mã nguồn (`services/core/app/config.py:90`) nhưng được đặt `true` trong bản chạy demo `docker-compose.yml` và `.env.example` (quyết định D19). Khi bật, bộ kiểm thử Postman đã xác nhận cả ba ca kiểm tra từ chối `403 consent_required` hoạt động đúng (`docs/course/soa/api/fault-results.md`).

Chạy lại kiểm tra mã lỗi trong mã nguồn: `rg -n 'code = "(already_has_home|home_read_only|detail_restricted|home_owner_required|demo_home_read_only|invite_invalid|invite_rate_limited|guest_cannot_join|home_has_members|demo_full|demo_rate_limited|demo_forbidden|demo_not_for_members|consent_required|copilot_rate_limited)"' services libs`.

## 2.4. Luồng nghiệp vụ chính

Đáp ứng M1.

Toàn bộ hoạt động nghiệp vụ của WattPrint xoay quanh vòng đời của dữ liệu điện năng từ công tơ tới quyết định của người dùng. Hệ thống có 23 luồng backend (B1 đến B23) và 15 luồng client (C1 đến C15) được lập chỉ mục đầy đủ tại `docs/course/ba/business-flows.md:21-70`. Hình 2.1 tóm tắt luồng nghiệp vụ chính xuyên suốt ba chặng xử lý.

![Hình 2.1. Luồng nghiệp vụ chính từ số đo công tơ tới bảng điều khiển, cảnh báo và trợ lý Wappi](img/ch02-luong-chinh.png)

*Hình 2.1. Luồng nghiệp vụ chính từ số đo công tơ tới bảng điều khiển, cảnh báo và trợ lý Wappi.*

Chặng một là thu thập và tách tải (luồng B4, B5). Tiến trình `replay` phát lại số đo công suất của nhà mẫu REFIT House 2 mỗi 5 giây vào bảng `tb_reading` trong cơ sở dữ liệu TimescaleDB (`services/core/scripts/replay_refit.py`, `services/core/app/modules/ops/services/ingest.py:87`). Mỗi 60 giây, tiến trình `nilm` đọc cửa sổ số đo mới, chạy mô hình PyTorch tách công suất từng thiết bị và ghi kết quả cùng mốc xử lý vào `tb_device_estimate` trong cùng một giao dịch (`services/core/app/modules/nilm/worker.py:21-58`).

Chặng hai là tổng hợp, tính hóa đơn và phát hiện bất thường trong dịch vụ `energy` (luồng B6, B7, B8). Các bảng tổng hợp liên tục của TimescaleDB tự động gộp số đo theo giờ (`1h`) và theo ngày (`1d`). Tiến trình `api` phục vụ bảng điều khiển trực tiếp qua REST và luồng SSE cập nhật mỗi 3 giây (`services/core/app/modules/energy/routes/dashboard.py:25`), đồng thời tính tiền điện sáu bậc EVN và dự báo cuối kỳ bằng LightGBM (`services/core/app/modules/billing/services/bill.py`). Song song đó, tiến trình `insight` chạy định kỳ mỗi 5 phút để phát hiện công suất bất thường, cảnh báo sắp vượt bậc giá điện và kiểm tra ngưỡng `watch` do người dùng đặt (`services/core/app/modules/insight/worker.py:32-41`).

Chặng ba là tiêu thụ dữ liệu và tương tác người dùng (luồng B9 đến B20). Dữ liệu đi ra người dùng theo ba nhánh chính:

- Nhánh bảng điều khiển và quản trị hộ gia đình: chủ nhà và thành viên xem công suất, hóa đơn, phản hồi cảnh báo, chia sẻ nhà bằng mã mời (B18) hoặc xóa tài khoản qua saga nhiều bước (B20).
- Nhánh thông báo bất đồng bộ: khi `insight` ghi một cảnh báo đủ điều kiện (`warning`, `critical` hoặc `tier_near`), nó ghi đồng thời bản ghi vào `tb_outbox` để phát sự kiện `energy.alert.opened` qua RabbitMQ. Dịch vụ `notification` nhận sự kiện vào hàng gửi rồi ở pha gửi mới gọi `account` kiểm tra lại quyền nhận và trạng thái đồng ý email trước khi gửi qua SMTP (`docs/system/architecture/target.md:141-145`).
- Nhánh trợ lý AI Wappi: người dùng gửi câu hỏi tới `POST /api/v1/copilot/chat` (B13). Dịch vụ `copilot` kiểm tra đồng ý `wappi`, ẩn danh thông tin cá nhân, kiểm tra giới hạn 20 câu mỗi phút rồi mở luồng SSE gọi LLM. Khi cần dữ liệu hộ gia đình, `copilot` gọi các công cụ của `energy` qua HTTP nội bộ hoặc gọi `text2sql` (B14) để sinh và chạy SQL trên bản đọc riêng bị ràng buộc phạm vi nhà và mức chi tiết (`services/copilot/copilot_service/routes/copilot.py:44-70`, `services/copilot/copilot_service/services/tools.py:143-221`).

Chạy lại kiểm tra tổng số luồng nghiệp vụ đã đặc tả: `rg -c '^\| B[0-9]+' docs/course/ba/business-flows.md` (23 luồng backend) và `rg -c '^\| C[0-9]+' docs/course/ba/business-flows.md` (15 luồng client).
