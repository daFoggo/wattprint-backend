# Chương 1. Giới thiệu bài toán và nghiệp vụ

Chương này nêu bài toán WattPrint giải, các vai trò trong một nhà, quy tắc nghiệp vụ mà service kiểm tra, luồng nghiệp vụ chính và phân công của nhóm.

## 1.1. Bài toán

Hộ gia đình thường chỉ biết tiền điện khi nhận hóa đơn cuối kỳ. Công tơ tổng cho biết tổng điện năng, không cho biết thiết bị nào dùng nhiều điện. Người dùng cũng không biết lúc nào nhà sắp sang bậc giá cao hơn của biểu giá sinh hoạt bậc thang.

WattPrint nhận chuỗi công suất của công tơ tổng. Mô hình NILM (Non-Intrusive Load Monitoring, tách tải không cần gắn cảm biến riêng) tách ra điện năng của từng thiết bị. Từ dữ liệu đó, hệ thống tính tiền điện theo bậc, dự báo tiền cuối kỳ, cảnh báo khi công suất bất thường và gửi thông báo. Trợ lý Wappi trả lời câu hỏi về điện năng của nhà bằng ngôn ngữ tự nhiên.

Người dùng dùng hai ứng dụng khách. Ứng dụng web Next.js gọi API từ máy chủ của nó, theo mô hình BFF (backend for frontend). Ứng dụng Android viết bằng Expo gọi thẳng API. Cả hai đi qua cùng một cổng Envoy và dùng cùng tài khoản Keycloak.

Hệ thống chạy với dữ liệu thật đã công bố. Ba nhà mẫu là REFIT House 2, REFIT House 5 (Anh) và Plegma House 1 (Hy Lạp). Tiến trình `replay` phát lại số đo của các nhà này theo thời gian thực, nên mọi chức năng có dữ liệu để chạy mà không cần công tơ thật.

## 1.2. Người dùng và quyền trong nhà

Mỗi người dùng thuộc tối đa một nhà. Quyền của họ trong nhà có hai thuộc tính, lưu ở bảng `tb_home_member` của service `account`. Vai trò (`role`) quyết định người đó được ghi gì. Mức chi tiết (`detail`) quyết định người đó được xem dữ liệu mịn đến đâu.

| Vai trò | Mức chi tiết | Được làm | Không được làm |
|---|---|---|---|
| `owner` (chủ nhà) | `full` | Xem mọi số liệu, sửa thông tin nhà, mời và xóa thành viên, đổi mức chi tiết của thành viên, xóa lịch sử đo | Xóa tài khoản khi nhà còn thành viên khác |
| `member` | `full` | Xem số liệu theo giờ và trực tiếp, phản hồi cảnh báo, đặt ngưỡng theo dõi, chạy kế hoạch tiết kiệm, hỏi Wappi, tự rời nhà | Sửa nhà, mời hoặc xóa người khác |
| `member` | `daily` | Như `member full` nhưng chỉ xem tổng theo ngày | Xem công suất theo giờ, luồng trực tiếp |
| `viewer` (người xem nhà mẫu) | `full` | Xem nhà mẫu, tạo kế hoạch tiết kiệm riêng, hỏi Wappi | Thay đổi trạng thái chung của nhà, nhận mã mời vào nhà thật khi là khách |

Bảng 1.1. Vai trò và mức chi tiết trong một nhà.

Người chưa có tài khoản vào xem nhà mẫu bằng tài khoản khách. Service `account` tạo một người dùng Keycloak thật cho khách, sống 24 giờ, với vai trò `viewer`. Nhờ vậy khách đi qua đúng các bước kiểm tra quyền như người dùng thật.

## 1.3. Quy tắc nghiệp vụ

Bảng 1.2 liệt kê các quy tắc nghiệp vụ mà service kiểm tra. Mỗi quy tắc có một mã HTTP và một mã lỗi `code` riêng trong thân phản hồi. Ứng dụng khách dựa vào `code` để hiện đúng thông báo cho người dùng.

| # | Quy tắc | Service | Phản hồi khi vi phạm |
|---|---|---|---|
| 1 | Một tài khoản chỉ thuộc một nhà | `account` | 409 `already_has_home` |
| 2 | Mã mời gồm 10 ký tự, hiệu lực 7 ngày, chỉ dùng một lần | `account` | 404 `invite_invalid` |
| 3 | Mỗi tài khoản thử mã mời tối đa 10 lần trong 15 phút | `account` | 429 `invite_rate_limited` |
| 4 | Tài khoản khách không vào được nhà thật | `account` | 403 `guest_cannot_join` |
| 5 | Chỉ chủ nhà được mời, xóa thành viên, sửa nhà và xóa lịch sử đo | `account`, `energy` | 403 `home_owner_required` |
| 6 | Người xem chỉ đọc, không đổi trạng thái chung của nhà | `account`, `energy` | 403 `home_read_only` |
| 7 | Thành viên mức `daily` không xem dữ liệu mịn hơn một ngày | `energy` | 403 `detail_restricted` |
| 8 | Chủ nhà không xóa được tài khoản khi nhà còn thành viên | `account` | 409 `home_has_members` |
| 9 | Xóa tài khoản cần đăng nhập lại trong 300 giây hoặc mã xác minh | `account` | 403 `step_up_required` |
| 10 | Tối đa 500 khách cùng lúc, trong đó 100 khách Android. Mỗi phút tạo tối đa 20 khách trên toàn hệ thống và 5 khách cho một địa chỉ | `account` | 503 `demo_full`, 429 `demo_rate_limited` |
| 11 | Mỗi người tối đa 10 ngưỡng theo dõi đang chạy, không trùng nhau, không đặt ngưỡng đã vượt | `energy` | 409 `too_many`, `duplicate_watch`, `already_crossed` |
| 12 | Mỗi người chỉ có một kế hoạch tiết kiệm đang chạy trong một nhà | `energy` | 409 `plan_exists` |
| 13 | Dữ liệu của nhà chỉ được gửi tới mô hình AI bên ngoài khi người dùng đã đồng ý | `copilot` | 403 `consent_required` |
| 14 | Mỗi người hỏi Wappi tối đa 20 câu mỗi phút | `copilot` | 429 `copilot_rate_limited` |
| 15 | Thư gửi thử chỉ đi khi người dùng đồng ý nhận email | `notification` | 409 `no_email_consent` |

Bảng 1.2. Quy tắc nghiệp vụ và mã lỗi.

Ba quy tắc cần chống tranh chấp khi hai yêu cầu đến cùng lúc. Nhận mã mời (quy tắc 1, 2) và bắt đầu xóa tài khoản (quy tắc 8) cùng lấy một khóa giao dịch PostgreSQL theo nhà. Một thành viên mới vì vậy không lọt vào nhà đúng lúc chủ nhà đang được kiểm tra để xóa tài khoản. Khi việc xóa đã bắt đầu, lời mời bị từ chối với 409 `home_closing`. Việc dùng mã mời là một câu `UPDATE ... RETURNING`, nên hai yêu cầu song song không dùng được cùng một mã.

## 1.4. Luồng nghiệp vụ chính

Hình 1.1 cho thấy dữ liệu đi từ công tơ tới người dùng qua ba chặng.

![Hình 1.1. Luồng nghiệp vụ chính từ số đo công tơ tới người dùng](img/ch02-luong-chinh.png)

Chặng đầu là thu thập và tách tải. Tiến trình `replay` kiểm mỗi 5 giây và ghi số đo theo nhịp của bộ dữ liệu vào bảng chuỗi thời gian `tb_reading` của TimescaleDB. Mỗi 60 giây, tiến trình `nilm` đọc số đo mới, chạy mô hình PyTorch và ghi ước tính theo thiết bị.

Chặng hai là tính toán trong service `energy`. Tiến trình `api` phục vụ bảng điều khiển qua REST và luồng SSE cập nhật mỗi 3 giây. Nó tính tiền điện theo biểu giá bậc thang của EVN, lưu theo phiên bản có ngày hiệu lực. Tiến trình `insight` chạy các việc định kỳ, gồm kiểm tra bất thường mỗi 5 phút, kiểm tra ngưỡng theo dõi mỗi phút và dự báo hằng ngày.

Chặng ba là đưa kết quả tới người dùng theo ba đường:

- Bảng điều khiển đọc dữ liệu qua REST và SSE.
- Khi `insight` mở một cảnh báo, `energy` phát sự kiện `energy.alert.opened` qua RabbitMQ. Service `notification` nhận sự kiện, hỏi `account` ai được nhận, rồi gửi email cho người dùng web hoặc thông báo đẩy FCM cho điện thoại Android.
- Người dùng hỏi Wappi qua `copilot`. Service này gọi công cụ của `energy` để lấy số liệu và gọi `text2sql` khi câu hỏi cần truy vấn dữ liệu tự do.

## 1.5. Sản phẩm

WattPrint có hai ứng dụng dùng chung API production: bảng điều khiển web tại `https://wattprint-dashboard.vercel.app` và ứng dụng Android. Các ảnh dưới đây chụp nhà demo REFIT House 2 ngày 18/12 và 20/12/2026.

Hình 1.2 là trang Tổng quan của web. Trang gom điện năng theo thiết bị, hóa đơn kỳ này theo bậc giá và cảnh báo gần nhất, lấy số liệu từ `energy` qua Envoy.

![Hình 1.2. Trang Tổng quan của bảng điều khiển web](img/web-tong-quan.png)

Hình 1.3 là trang chi tiết một thiết bị. Số liệu ở đây là ước tính của mô hình tách tải, gồm công suất, điện năng mỗi ngày và nhật ký lần chạy.

![Hình 1.3. Chi tiết thiết bị trên web](img/web-thiet-bi.png)

Ứng dụng Android có cùng chức năng, bố cục riêng cho điện thoại. Hình 1.4 là các màn theo dõi điện năng và thiết bị.

![Hình 1.4. Ứng dụng Android: hôm nay, thống kê, danh sách và chi tiết thiết bị](img/app-tong-quan.png)

Hình 1.5 là các màn tiền điện, kế hoạch tiết kiệm, cài đặt thông báo đẩy và Wappi. Web gửi cảnh báo qua email, còn Android nhận thông báo đẩy FCM từ cùng service `notification`.

![Hình 1.5. Ứng dụng Android: tiền điện, kế hoạch tránh bậc, thông báo đẩy và Wappi](img/app-hoa-don.png)

## 1.6. Phân công

Nhóm có ba thành viên. Mỗi người phụ trách một số service và trả lời sâu về thiết kế, mã và đánh đổi của phần mình.

| Thành viên (MSV) | Vai trò | Service phụ trách | Phần báo cáo |
|---|---|---|---|
| Nguyễn Trường Giang (B23DCCC055) | Trưởng nhóm, full-stack, AI/Data | `energy`, `copilot`, `text2sql` | Soát toàn bộ báo cáo, cung cấp số liệu kỹ thuật |
| Lê Thị Hà (B23DCCC056) | Full-stack, kiểm thử | `account` | Bài toán và nghiệp vụ, kiến trúc, khai báo dùng AI |
| Nguyễn Thị Quỳnh Trang (B23DCCC160) | Full-stack, trưởng kiểm thử | `notification` | Thiết kế API, độ tin cậy, triển khai và kiểm thử, đánh giá |

Bảng 1.3. Phân công theo service.
