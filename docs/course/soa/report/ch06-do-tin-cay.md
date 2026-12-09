# Chương 6. Độ tin cậy và thí nghiệm lỗi

Chương này trình bày cơ chế bảo vệ giao tiếp liên dịch vụ của WattPrint và kết quả thực nghiệm khi các thành phần dừng hoặc treo. Mọi số liệu trong chương lấy từ kết quả đo thật trong `docs/course/soa/api/fault-results.md`, `docs/work/2026-12-09-course-docs/baseline-fa.md` và bốn tệp đầu ra thô `docs/work/2026-12-09-course-docs/fault-*-raw.txt`.

## 6.1. Bảng timeout, quy tắc thử lại và phân loại lỗi

Đáp ứng M5.

Hệ thống đặt giới hạn thời gian cho mọi lời gọi mạng ở cả hai tầng: cổng Envoy và từng dịch vụ phía sau. Mọi địa chỉ dịch vụ trong mạng nội bộ lấy từ biến môi trường của từng service, như `settings.account_url`, `settings.energy_url`, `settings.notification_url` và `settings.text2sql_url`. Riêng danh sách cluster phía sau cổng Envoy được khai báo tĩnh trong `envoy/envoy.yaml:215-257` vì các container chia sẻ cùng mạng Docker Compose.

Mỗi dịch vụ trong bốn service HTTP chính đều mở endpoint `GET /api/v1/health` chạy truy vấn `SELECT 1` vào cơ sở dữ liệu riêng để kiểm tra khả năng kết nối thật, ví dụ `services/core/app/routers/health.py`. Qua cổng Envoy, chỉ route `/api/v1/health` của `energy` đi ra ngoài tại `envoy/envoy.yaml:123-124`. Bốn service còn lại dùng endpoint sức khỏe nội bộ cho healthcheck của Docker Compose.

Bảng 6.1 tổng hợp cấu hình timeout, quy tắc thử lại và cách phản hồi lỗi của toàn bộ các đường gọi trong hệ thống.

*Bảng 6.1. Bảng timeout, thử lại và xử lý lỗi theo từng đường gọi.*

| Đường gọi | Timeout | Quy tắc thử lại | Phản hồi khi lỗi | Nguồn trong mã |
|---|---|---|---|---|
| Envoy tới `account` (`ext_authz`) | Tổng 2 s | Không thử lại | Trả `503` (fail-closed) | `envoy/envoy.yaml:78-87` |
| Envoy tới các service REST | 2 s đến 120 s tùy route; SSE không đặt tổng, chỉ đặt idle 60 s, 150 s, 300 s | 1 lần cho một số route `GET` với `connect-failure,refused-stream,reset` | Trả `503` hoặc `504` | `envoy/envoy.yaml:123-214` |
| `ServiceClient` mặc định giữa các service | Kết nối 0,5 s, tổng 2 s | 2 lần với `GET` hoặc lệnh ghi có `Idempotency-Key`, backoff `0,2 s * 2^attempt` | `503 <tên>_unavailable`, `504 <tên>_timeout`, mở breaker 30 s sau 5 lần thử hỏng | `libs/wattprint_common/wattprint_common/http.py:36-47,103-132` |
| `energy` gọi `account` kiểm tra quyền thành viên | Mặc định `ServiceClient`, cache 30 s | Như `ServiceClient` | Đóng chặt: trả mức `daily`, không ai là chủ nhà | `services/core/app/common/membership.py:15,30-51` |
| `copilot` gọi 15 công cụ của `energy` | Kết nối 1 s, tổng 30 s; lệnh ghi dài 130 s | `retries=0` để không vượt ngưỡng idle 150 s của Envoy | Công cụ báo lỗi cho mô hình, luồng chat vẫn trả lời | `services/copilot/copilot_service/services/tool_client.py:20,27-38` |
| `copilot` gọi LLM (OpenRouter) | Kết nối 5 s, tổng 20 s | Không thử lại trên cùng nhà cung cấp; đổi nhà cung cấp khác nếu chưa phát chữ | `503 copilot_unavailable` trước khi mở luồng; luồng đã mở thì HTTP `200` kèm sự kiện SSE `error` | `services/copilot/copilot_service/services/llm.py:99-126,146` |
| `copilot` gọi bộ lọc an toàn (Llama Guard) | Kết nối 5 s, tổng 10 s | Không thử lại | Bỏ qua lọc để không chặn câu hỏi | `services/copilot/copilot_service/services/guard.py:45` |
| `copilot` và `energy` gọi `text2sql` | Tổng 120 s | Không thử lại (`retries=0`) | `copilot` dùng luồng `httpx` thô nên không có breaker; `energy` dùng `ServiceClient` trả `503`/`504` rồi công cụ từ chối | `services/copilot/copilot_service/services/tools.py:186`, `services/core/app/modules/tools/services/tools.py:737-745` |
| `text2sql-worker` kéo bản đọc từ `energy` | Kết nối 1 s, tổng 30 s | Không thử lại ngay, chờ chu kỳ đồng bộ kế tiếp | Giữ nguyên bản đọc đã lưu trước đó | `services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py:141-148` |
| `energy` gọi OpenWeather | Tổng 5 s | Không thử lại | Trả `503 weather_unavailable` | `services/core/app/modules/energy/services/weather.py:102` |
| `account` lấy JWKS từ Keycloak | Tổng 5 s | Không thử lại | Trả `503 identity_provider_unavailable` | `services/account/account_service/services/token.py:9` |
| `account` tạo khách demo và xóa user Keycloak | Tổng 10 s | Quét lại nền với backoff từ 1 phút đến 1 giờ | Khách demo trả `503 demo_unavailable`; xóa tài khoản trả `202` theo saga | `services/account/account_service/services/demo.py:318`, `services/account/account_service/services/account.py:132` |
| `notification` gửi thư SMTP | Tổng 20 s | Thử lại sau 1, 5, 30 phút, tối đa 5 lần | Chuyển trạng thái sang `DEAD` | `services/notification/notification_service/services/sender.py:31-34,49` |
| `notification` gửi Telegram | Tổng 5 s | Dùng chung hàng đợi thử lại với SMTP | Chuyển trạng thái sang `DEAD` | `services/notification/notification_service/services/sender.py:64-72` |
| Mất kết nối cơ sở dữ liệu | Theo pool kết nối | Không thử lại | Trả `503 database_unavailable` kèm header `Retry-After: 5` | `libs/wattprint_common/wattprint_common/exceptions.py:136-155` |

Hệ thống phân tách rõ lỗi nghiệp vụ và lỗi hạ tầng trong `libs/wattprint_common/wattprint_common/http.py:126-131` và `libs/wattprint_common/wattprint_common/exceptions.py:97-155`. Khi dịch vụ đích trả mã `4xx`, `ServiceClient` chuyển nguyên trạng phản hồi về nơi gọi, không thử lại và đặt lại bộ đếm lỗi của breaker về `0`. Khi dịch vụ đích quá giờ, từ chối kết nối hoặc trả `5xx`, `ServiceClient` tăng bộ đếm lỗi và phát `504 <tên>_timeout` hoặc `503 <tên>_unavailable` kèm header `Retry-After`. Thân phản hồi lỗi của các service thống nhất theo định dạng `{"detail", "code"}`, còn lỗi do Envoy tự sinh cho `401`, `429` và `503` cũng giữ hai trường `code` và `detail` tại `envoy/envoy.yaml:19-32`.

## 6.2. Cơ chế circuit breaker và bulkhead

Đáp ứng M5, B3.

Cơ chế ngắt mạch và giới hạn đồng thời nằm trong lớp `ServiceClient` tại `libs/wattprint_common/wattprint_common/http.py:30-133`. Mỗi cặp gọi tạo một thực thể `ServiceClient` riêng cho từng dịch vụ đích nên sự cố ở một đích không làm ngắt kết nối tới các đích khác.

Circuit breaker hoạt động với ba trạng thái `Closed`, `Open` và `Half-Open` như Hình 6.1. Breaker đếm số lần thử hỏng liên tiếp (`_failures`), không đếm số lời gọi cấp ứng dụng. Cách đếm này giúp ngắt mạch sớm khi dịch vụ đích bị treo vì một lời gọi `GET` mặc định có 1 lần gọi đầu và 2 lần thử lại, tức 3 lần thử. Sau 5 lần thử hỏng liên tiếp (`breaker_failures = 5`, `http.py:45,73-77`), breaker đặt mốc `_open_until` bằng hiện tại cộng `30 s` (`breaker_open_s = 30.0`, `http.py:46`).

![Hình 6.1 Máy trạng thái circuit breaker trong ServiceClient](img/breaker-states.png)

*Hình 6.1. Máy trạng thái circuit breaker trong `ServiceClient` (`libs/wattprint_common/wattprint_common/http.py:61-132`).*

Trong trạng thái `Open`, mọi yêu cầu mới bị `_check_breaker` từ chối ngay với mã `503` trong `0 ms` và kèm `Retry-After` bằng số giây còn lại (`http.py:63-65`). Sau bản sửa lỗi half-open (`commit 04255f2`), vòng lặp thử lại trong `_send` kiểm tra điều kiện `self._open_until > time.monotonic()` ngay sau mỗi lần thử hỏng (`http.py:117,123,130`). Khi breaker vừa chuyển sang `Open` giữa chừng, lời gọi dừng ngay thay vì tiếp tục chạy các lần thử lại còn dư.

Khi hết cửa sổ `30 s`, lời gọi đầu tiên đi vào trạng thái `Half-Open`: `_check_breaker` đặt cờ `_trial = True` và đặt `_failures = breaker_failures - 1` (`http.py:68-70`). Các lời gọi song song đến trong lúc này nhận ngay `503` với `Retry-After: 1` (`http.py:66-67`). Nếu lần thử thành công với mã dưới `500`, breaker đặt lại `_failures = 0`, `_open_until = 0.0` và quay về `Closed` (`http.py:126-128`). Nếu lần thử thất bại, `_failed` tăng `_failures` lên `5` và mở lại breaker ngay sau đúng 1 lần thử, không lặp lại retry (`http.py:73-77,117`).

Bulkhead ở tầng ứng dụng dùng `asyncio.Semaphore(max_concurrent)` với giá trị mặc định `32` (`http.py:47,55,98-99`). Trước khi gửi mạng, `_send` kiểm tra `self._slots.locked()`. Nếu toàn bộ khe đang bận, lời gọi bị từ chối ngay với `503` thay vì xếp hàng làm cạn bộ nhớ và vòng lặp sự kiện. Ở tầng cổng, Envoy đặt thêm ngưỡng bulkhead theo cluster với `max_connections: 256`, `max_pending_requests: 128` và `max_requests: 256` cho bốn cluster `api`, `account`, `notification` và `copilot` (`envoy/envoy.yaml:223-251`). Envoy chủ ý không bật `outlier_detection` vì mỗi cluster chỉ có một container đích; việc loại host duy nhất sẽ đẩy Envoy vào panic mode và chặn toàn bộ lưu lượng của service đó (`envoy/envoy.yaml:225-227`).

Một giới hạn thiết kế cần nêu rõ là ba đường gọi không đi qua `ServiceClient`: luồng stream từ `copilot` sang `text2sql` (`services/copilot/copilot_service/services/tools.py:186`), lời gọi LLM tới OpenRouter (`llm.py:149-156`) và lời gọi Keycloak từ `account`. Luồng OpenRouter dùng cơ chế nghỉ riêng `copilot_llm_cooldown_s = 60 s` (`llm.py:113`).

## 6.3. Thí nghiệm lỗi trước khi tách service (K1 đến K6)

Đáp ứng M8.

Nhóm tiến hành sáu thí nghiệm lỗi K1 đến K6 vào ngày 02/12/2026 trên kiến trúc một API cũ trước khi tách năm service (`docs/course/soa/api/fault-results.md:1-118`). Kết quả này là mốc đối chiếu "trước" để đánh giá hiệu quả cô lập lỗi sau khi tách service ở Mục 6.4. Token kiểm thử lấy từ luồng khách demo (`POST /demo/homes/2/guest`), không dùng tài khoản thật.

Điều kiện nền cần ghi nhận trung thực ở phép đo ngày 02/12: dịch vụ `text2sql` lúc đo chưa đăng ký kết nối cơ sở dữ liệu (`GET :11101/api/v1/database-connections` trả `[]`), nên công cụ `query_data` đã trả `ok=false` ngay từ trạng thái "trước" (`fault-results.md:12`). Vì vậy K1 và K2 chỉ phản ánh sự khác biệt khi `text2sql` chạy, treo hoặc dừng, không đo được một câu trả lời SQL thành công.

Bảng 6.2 tóm tắt kết quả sáu kịch bản trên kiến trúc một API cũ.

*Bảng 6.2. Tóm tắt kết quả thí nghiệm lỗi K1 đến K6 trên kiến trúc một API (02/12/2026).*

| Kịch bản | Thao tác gây lỗi | Trạng thái trước | Trạng thái trong lỗi | Trạng thái sau hồi phục | Ghi nhận chính |
|---|---|---|---|---|---|
| K1. Dừng `text2sql` | `docker stop` trong 77 s | Chat `200×5` (trung vị 7,10 s), `overview` `200×20` (0,019 s) | Chat `200×5` (trung vị 10,29 s), `overview` `200×20` (0,021 s) | Chat `200×5` (trung vị 8,06 s), hồi phục healthy sau 11,6 s | Luồng chat không sập, mô hình giải thích bằng lời; API không ghi log cảnh báo (`fault-results.md:20-28`) |
| K2. Treo `text2sql` | `docker pause` trong 131 s | `overview` `200` (0,019 s) | 1 lượt chat mất 127,1 s, công cụ hết giờ đúng 120 016 ms; `overview` `200×21` (trung vị 0,019 s) | `/openapi.json` trả `200` trong 5,86 ms sau `unpause` | Timeout 120 s hoạt động chính xác, không chặn các route năng lượng khác (`fault-results.md:32-40`) |
| K3. Dừng Keycloak | `docker stop` trong 123 s | `users/me` `200×20` (0,006 s), `demo/guest` `200×5` (0,149 s), `kid` lạ `401×5` (0,003 s) | `users/me` với token A và B đều `200×20` (0,006 s); `demo/guest` `503×5` (3,880 s); `kid` lạ `503×5` (4,001 s) | Mọi route về `200`/`401` sau 9,6 s khởi động lại | Bộ nhớ đệm JWKS giúp token hợp lệ tiếp tục chạy khi Keycloak dừng (`fault-results.md:46-55`) |
| K4. Treo Keycloak khi xóa tài khoản | `docker pause` lúc gọi `DELETE /users/me` | Đối chứng khỏe: `204` trong 0,165 s, xóa sạch DB và Keycloak | `503 account_delete_unavailable` sau 10,019 s; dòng `tb_users` đã mất nhưng user vẫn còn trong Keycloak | Gọi lại sau `unpause` trả `204` trong 0,073 s | Lỗi bỏ lại tài khoản mồ côi trên Keycloak, buộc người dùng tự gọi lại (`fault-results.md:61-68`) |
| K5. Lỗi nhà cung cấp LLM | Container riêng `OPENROUTER_API_KEY` sai | API chính `200` (12,928 s và 12,072 s), sự kiện `done` | 5 lượt đầu `200` (0,127 s đến 0,474 s), sự kiện SSE `error` `copilot_unavailable`; sau 65 s vẫn `200` (0,119 s đến 0,339 s) | Không áp dụng (chạy trên container thử riêng) | Không trả `503` vì luồng SSE đã mở; khi mọi provider đều đang nghỉ, `llm.stream` vẫn thử lại (`llm.py:102`, `fault-results.md:74-88`) |
| K6. Dừng TimescaleDB | `docker stop -t 2` trong 50 s | Mọi route `200×20` (trung vị 0,005 s đến 0,019 s) | Toàn bộ `health`, `demo/homes`, `provinces`, `overview`, `users/me` trả `500` văn bản thuần sau 3,86 s đến 4,00 s | `health` `200` sau 1,3 s, `overview` `200` sau 2,8 s; 3 worker thoát và tự khởi động lại | Không cô lập được lỗi; 2 048 dòng log lỗi ASGI; SSE đóng đột ngột ở giây 9,88 (`fault-results.md:94-107`) |

Chạy lại: K1 đến K6 là mốc lịch sử ngày 02/12/2026 trên nhánh đơn khối trước khi tách service nên không chạy lại trực tiếp trên cây mã hiện tại; bản ghi đầy đủ lưu tại `docs/course/soa/api/fault-results.md:1-118`.

## 6.4. Thí nghiệm lỗi sau khi tách service (M7)

Đáp ứng M8.

Sau khi tách hệ thống thành năm service độc lập sau cổng Envoy, nhóm chạy lại các kịch bản dừng từng container bằng script `docs/course/soa/api/fault_m7.sh` vào ngày 03/12/2026 (`fault-results.md:119-168`) và bổ sung hai kịch bản dừng `energy` và `text2sql` vào ngày 09/12/2026 (`baseline-fa.md:45-88`). Mỗi trạng thái đo 10 mẫu mỗi route đi qua cổng Envoy. Trước khi dừng và sau khi bật lại container, toàn bộ route trong bảng đều trả `200` với độ trễ trung vị từ `0,005 s` đến `0,06 s`.

### 6.4.1. Cô lập lỗi đồng bộ qua cổng Envoy

Bảng 6.3 so sánh phản hồi của sáu route chính khi dừng từng thành phần hạ tầng hoặc dịch vụ nghiệp vụ.

*Bảng 6.3. Mã phản hồi và độ trễ trung vị (giây) qua cổng Envoy khi dừng từng container.*

| Route qua Envoy | Tắt `account` (03/12) | Tắt `copilot-db` (03/12) | Tắt `db` của `energy` (03/12) | Tắt `api` (`energy`, 09/12) | Tắt `text2sql` (09/12) |
|---|---|---|---|---|---|
| `GET /health` (`energy`) | `200`, 0,006 | `200`, 0,005 | `504`, 2,004 | `503×10`, 0,003 | `200×10`, 0,005 |
| `GET /homes/provinces` (công khai) | `200`, 0,006 | `200`, 0,007 | `504×6` `503×4`, 5,002 | `503×10`, 0,003 | `200×10`, 0,006 |
| `GET /energy/overview` | `503`, 0,003 | `200`, 0,027 | `503`, 3,874 | `503×10`, 0,015 | `200×10`, 0,034 |
| `GET /users/me` | `503`, 0,003 | `200`, 0,013 | `200`, 0,012 | `200×10`, 0,013 | `200×10`, 0,011 |
| `GET /notifications` | `503`, 0,003 | `200`, 0,013 | `200`, 0,012 | `200×10`, 0,016 | `200×10`, 0,011 |
| `GET /copilot/conversations` | `503`, 0,003 | `503`, 3,883 | `503×3` `200×7`, 0,013 | `503×2` `200×8`, 0,063 | `200×10`, 0,018 |

Chạy lại: `& "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_m7.sh energy` và thay đối số bằng `text2sql`, `account`, `copilotdb`, `db` trên stack `btl-wattprint`.

Kết quả chỉ ra ba điểm thay đổi rõ rệt so với K6 trên kiến trúc cũ:

- Khi tắt `db` của `energy` hoặc tắt hẳn container `api`, toàn bộ route của `account` (`/users/me`) và `notification` (`/notifications`) vẫn trả `200` trong `11 ms` đến `16 ms`. Ở K6 trước đó, mất database làm mọi route đều trả `500` văn bản thuần (`fault-results.md:96-103,138`).
- Khi tắt `copilot-db`, chỉ duy nhất `copilot` trả `503` (trung vị `3,883 s`), còn `energy`, `account` và `notification` hoạt động bình thường. Tương tự, khi tắt `text2sql`, mọi route qua gateway đều trả `200×10`; chỉ lệnh hỏi trực tiếp từ `copilot` sang `text2sql` báo `httpx.ConnectError` ngay lập tức do DNS nội bộ Docker không còn phân giải tên container đã dừng (`baseline-fa.md:74-87`).
- Khi tắt `account`, mọi route yêu cầu đăng nhập đều trả `503` ngay trong `3 ms`, còn hai route công khai `/health` và `/homes/provinces` vẫn trả `200` (`6 ms`). Đây là hành vi fail-closed có chủ ý của `ext_authz` (`failure_mode_allow: false`, `envoy/envoy.yaml:82`) để không yêu cầu nào vượt qua kiểm tra quyền khi dịch vụ xác thực ngừng hoạt động. Do đó, kịch bản demo bảo vệ chọn dừng `energy` hoặc `text2sql` thay vì `account`.

Riêng `GET /copilot/conversations` xuất hiện 2 đến 3 mẫu `503` trên 10 mẫu khi `energy` hoặc `db` của `energy` dừng (`fault-results.md:134,139`, `baseline-fa.md:61`). Nguyên nhân nằm ở đường phụ thuộc khi `account` hỏi `energy` về mức chi tiết của nhà; phần này cần kiểm tra thêm để đảm bảo đóng sạch về mức `daily` không gây `503`.

### 6.4.2. Độ tin cậy trên luồng bất đồng bộ, bản đọc `text2sql` và saga xóa tài khoản

Nhóm đo thêm năm kịch bản cho luồng bất đồng bộ RabbitMQ, tách bản đọc `text2sql` và saga xóa tài khoản (`fault-results.md:141-168`).

*Bảng 6.4. Kết quả thí nghiệm trên luồng bất đồng bộ, bản đọc `text2sql` và saga xóa tài khoản.*

| Kịch bản | Trước lỗi | Trong lúc lỗi | Sau khi bật lại | Nguồn |
|---|---|---|---|---|
| Tắt RabbitMQ, phát `energy.alert.opened` | Outbox rỗng | Sự kiện nằm ở `tb_outbox` (1 dòng chưa phát), `notification` có 0 dòng | Outbox về 0 dòng, `notification` ghi đúng 1 dòng (`SKIPPED` vì nhà thử không có người nhận), không trùng | `fault-results.md:145` |
| Tắt `notification`, phát cảnh báo | Hàng đợi rỗng | Queue `notification.alerts` giữ 1 tin nhắn | `notification` tiêu thụ và ghi đúng 1 dòng, không trùng | `fault-results.md:146` |
| Tắt SMTP (Mailpit), gọi `POST /notifications/test` | Gửi thử thành công | Trả `202` sau `0,05 s`, dòng ghi `PENDING` với `attempts=1`; các route khác `200` | Lượt 1 chuyển `SENT` sau lần thử lại đầu (1 phút); lượt 2 Mailpit còn tắt nên tăng `attempts=2`, hẹn lại sau 5 phút | `fault-results.md:147` |
| Dừng `energy`, hỏi `text2sql` "How many devices does this home have?" | `200`, `29,0 s`, `answered`, 5 thiết bị | `200`, `34,7 s`, `answered`, 5 thiết bị (từ bản đọc riêng của `text2sql`) | `200`, `21,2 s`, `answered`, 5 thiết bị | `fault-results.md:155-159` |
| Treo Keycloak (`docker pause`) khi `DELETE /users/me` | K4 cũ: `503` sau `10,0 s`, bỏ lại user Keycloak | Saga mới: `202` kèm `saga_id` sau `8,0 s`, trạng thái `NOTIFICATION_ERASED`; token cũ nhận `409` | Saga tự quét và chuyển sang `DONE` trong khoảng 2 phút (vòng quét 60 s, ngưỡng treo 120 s) | `fault-results.md:163-167` |

Chạy lại: `& "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_m7.sh rabbitmq` và thay đối số bằng `notification`, `smtp`, `energy`, `keycloak`. Trạng thái `DEAD` sau 5 lần thử lại kéo dài hơn 1 giờ nên không đo trực tiếp trên stack mà được kiểm chứng bằng unit test trong `services/notification/tests/test_sending.py` (`fault-results.md:149`).

Ngoài các kịch bản trên, kịch bản hàng đợi chết (DLQ) được kiểm chứng thực tế qua script `services/core/scripts/demo_dlq.py` ngày 09/12/2026 (`docs/work/2026-12-09-course-docs/evidence.md:148-159`). Script đẩy một tin nhắn hỏng không phải JSON qua exchange `events` với khóa `demo.dlq` gắn tạm vào hàng đợi thật `core.energy.member`. Consumer từ chối tin nhắn đủ 6 lần giao (`x-delivery-limit = 5` lần giao lại sau lần đầu, `libs/wattprint_common/wattprint_common/events.py:29,40`), đưa tin sang `core.energy.member.dlq` (`depth = 1`). Khi chạy `replay_dlq`, tin nhắn quay lại hàng đợi chính, thất bại thêm 6 lần rồi trở về DLQ thay vì biến mất; cờ `--cleanup` gỡ binding tạm và xóa tin nhắn demo (`{"removed": 1}`).

Chạy lại: `docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'` rồi `docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq --cleanup'`.

## 6.5. Thí nghiệm circuit breaker, half-open và bulkhead khi container bị treo (M8)

Đáp ứng M5, M8, B3.

Ngày 09/12/2026, nhóm đo riêng hành vi của `ServiceClient` khi container đích bị đóng băng bằng `docker pause` trên hai dịch vụ `energy` (`btl-wattprint-api`) và `text2sql` (`btl-wattprint-text2sql`). Script đo là `docs/course/soa/api/fault_breaker.sh` gọi `docs/course/soa/api/fault_breaker.py`.

Bốn giới hạn phạm vi phải đọc kèm với số liệu trong Bảng 6.5 (`fault-results.md:178-183`):

1. Mọi lời gọi trong thí nghiệm này là lời gọi trực tiếp từ `ServiceClient` bên trong container `copilot` tới `http://api:11093` hoặc `http://text2sql:11093`, không đi qua cổng Envoy.
2. Cột "Trước" là image dựng ngày 04/12/2026 trước khi có bản sửa half-open (`commit 04255f2`), không phải phép đo khi tắt hoàn toàn breaker. Pha tắt breaker được đo riêng trong cùng script (`breaker off`, giữ nguyên `retries=2`, đặt ngưỡng mở vô cực).
3. Lệnh `docker pause` khác với `docker stop`. `docker pause` đóng băng tiến trình nên kết nối TCP bị treo tới hết timeout `2 s` của `ServiceClient`, còn `docker stop` làm DNS nội bộ báo `ConnectError` ngay lập tức như ở Mục 6.4.1. Do đó các con số giây dưới đây chỉ phản ánh kịch bản dịch vụ treo.
4. Script đặt `breaker_open_s = 10` giây để rút ngắn thời gian chạy thử nghiệm thay vì giá trị mặc định `30` giây trong mã vận hành (`fault_breaker.py:17,39`).

Bảng 6.5 đối chiếu kết quả đo trước và sau bản sửa half-open từ bốn tệp thô `fault-energy-raw.txt`, `fault-energy-after-raw.txt`, `fault-text2sql-before-raw.txt` và `fault-text2sql-after-raw.txt`.

*Bảng 6.5. Kết quả đo `ServiceClient` trước và sau bản sửa half-open khi `docker pause` `energy` và `text2sql` (09/12/2026).*

| Pha đo | `energy` trước (image 04/12) | `energy` sau (image HEAD) | `text2sql` trước (image 04/12) | `text2sql` sau (image HEAD) |
|---|---|---|---|---|
| Trước khi `pause` (5 lượt) | `200`, 4–26 ms | `200`, 3–19 ms | `200`, 4–28 ms | `200`, 2–226 ms (lượt đầu 226 ms, 4 lượt sau 2–3 ms) |
| `pause`, breaker bật, lời gọi 1 (3 lần thử) | `504`, 6 611 ms | `504`, 6 609 ms | `504`, 6 608 ms | `504`, 6 610 ms |
| `pause`, breaker bật, lời gọi 2 (chạm ngưỡng 5 lần thử hỏng) | `504`, 6 608 ms (chạy đủ 3 lần thử) | `504`, 4 205 ms (dừng sau lần thử thứ 2) | `504`, 6 607 ms (chạy đủ 3 lần thử) | `504`, 4 206 ms (dừng sau lần thử thứ 2) |
| `pause`, breaker bật, lời gọi 3 đến 5 | `503`, 0 ms | `503`, 0 ms | `503`, 0 ms | `503`, 0 ms |
| Chờ 10 s, lượt thử `Half-Open` (lời gọi 6) | `504`, 6 611 ms (chạy 3 lần thử) | `504`, 2 003 ms (chạy đúng 1 lần thử) | `504`, 6 609 ms (chạy 3 lần thử) | `504`, 2 002 ms (chạy đúng 1 lần thử) |
| Ngay sau khi `Half-Open` hỏng (lời gọi 7) | `503`, 0 ms | `503`, 0 ms | `503`, 0 ms | `503`, 0 ms |
| `pause`, breaker tắt (3 lời gọi, `retries=2`) | `504`, 6 608–6 609 ms mỗi lượt | `504`, 6 609 ms mỗi lượt | `504`, 6 609 ms mỗi lượt | `504`, 6 610 ms mỗi lượt |
| Bulkhead: 10 lời gọi đồng thời, `max_concurrent=4`, `retries=0` | 4× `504` (2 002–2 003 ms), 6× `503` (0 ms) | 4× `504` (2 003 ms), 6× `503` (0 ms) | 4× `504` (2 002–2 003 ms), 6× `503` (0 ms) | 4× `504` (2 003–2 004 ms), 6× `503` (0 ms) |
| Sau `unpause` (lượt đầu và 3 lượt đóng) | `200`, 8 ms rồi 3–4 ms, đóng sau `0,0 s` | `200`, 5 ms rồi 3–4 ms, đóng sau `0,0 s` | `200`, 5 ms rồi 2–3 ms, đóng sau `0,0 s` | `200`, 5 ms rồi 2–3 ms, đóng sau `0,0 s` |

Chạy lại (trên PowerShell với Git Bash và stack `btl-wattprint`): `$env:MSYS_NO_PATHCONV='1'; & "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_breaker.sh energy` và thay `energy` bằng `text2sql` (`docs/work/2026-12-09-course-docs/evidence.md:192-196`).

## 6.6. Phân tích kết quả và giới hạn độ tin cậy

Đáp ứng M5, M8, B3.

Các con số đo được ở Bảng 6.5 khớp chính xác với thuật toán trong `libs/wattprint_common/wattprint_common/http.py:103-132`:

- Lời gọi 1 khi `pause` mất `6 609 ms`: gồm 3 lần thử hết giờ (`3 × 2 000 ms`) cộng hai khoảng chờ backoff (`200 ms + 400 ms = 600 ms`) và khoảng `9 ms` phụ phí hệ thống. Sau lời gọi 1, bộ đếm `_failures` đạt `3`.
- Lời gọi 2 ở image cũ ngày 04/12 mất `6 608 ms` vì vòng lặp chạy tiếp lần thử thứ ba dù lần thử thứ hai đã nâng `_failures` lên `5` và mở breaker. Ở image HEAD, lời gọi 2 chỉ mất `4 205 ms` (`2 × 2 000 ms + 200 ms` backoff), giảm `36,4%` độ trễ vì điều kiện kiểm tra `_open_until` dừng vòng thử ngay tại lần thử thứ năm (`http.py:117`).
- Lượt thử `Half-Open` (lời gọi 6) ở image cũ mất `6 611 ms` vì chạy cả 3 lần thử trước khi mở lại breaker. Ở image HEAD, lượt thử này chỉ mất `2 003 ms` (`1 × 2 000 ms`), giảm `69,7%` thời gian chờ và giảm hai phần ba lượng tải thử gửi tới dịch vụ đang kiệt quệ.
- Khi tắt breaker, ba lời gọi liên tiếp tốn gần `20 s` (`3 × 6 609 ms`) mà vẫn thất bại toàn bộ. Khi bật breaker, ba lời gọi 3 đến 5 kết thúc trong `0 ms`, bảo vệ worker khỏi tắc nghẽn.
- Ở pha bulkhead với `max_concurrent = 4`, 6 trong 10 lời gọi đồng thời bị từ chối tức thì trong `0 ms` với mã `503`, giữ đúng 4 khe chờ timeout `2 003 ms`. Khi container đích `unpause`, yêu cầu đầu tiên sau khi hết cửa sổ mở trả `200` trong `5 ms` và đóng lại breaker ngay ở `0,0 s`.

Bên cạnh các kết quả đạt được, thực nghiệm cũng bộc lộ bốn giới hạn độ tin cậy còn mở cần ghi nhận cho Chương 8:

- Đường stream từ `copilot` tới `text2sql` vẫn gọi `httpx` trực tiếp không qua `ServiceClient`, nên chưa có breaker riêng nếu `text2sql` treo kéo dài (`docs/debt.md:15`).
- Cơ chế nghỉ 60 giây của nhà cung cấp LLM trong `llm.py:102` không ngăn lượt gọi kế tiếp khi chỉ cấu hình duy nhất OpenRouter vì biểu thức `live = [...] or ready` luôn thử lại toàn bộ danh sách khi mọi nhà cung cấp đều đang nghỉ (`fault-results.md:87`).
- Cổng Envoy đã loại bỏ `unavailable` (chỉ có tác dụng với gRPC) khỏi `retry_policy`, giữ `connect-failure,refused-stream,reset` (`envoy/envoy.yaml:169,177,188,212`), nhưng vẫn chưa có bài đo tự động xác minh hành vi retry này trên cụm nhiều bản sao.
- Phản hồi `503` xuất hiện ở 2 đến 3 trên 10 mẫu của `GET /copilot/conversations` khi `energy` tắt cần được rà soát thêm ở tầng `account` để tách hoàn toàn khỏi phụ thuộc đồng bộ tới `energy`.
