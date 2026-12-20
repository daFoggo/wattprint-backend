# Chương 5. Độ tin cậy

## 5.1. Mục tiêu

Nhóm đặt ba mục tiêu cho độ tin cậy:

- Một service dừng thì chỉ các tính năng cần đến nó lỗi. Các tính năng còn lại vẫn trả lời bình thường.
- Lỗi trả về nhanh và rõ. Ứng dụng khách nhận 503 hoặc 504 có `code`, kể cả khi Envoy tự cắt route, không phải chờ hàng chục giây rồi nhận 500 văn bản thuần.
- Việc đã nhận không bị mất. Sự kiện, thư và bước xóa dữ liệu được làm tiếp khi phần bị lỗi chạy lại.

Chương này trình bày các cơ chế phục vụ ba mục tiêu trên và số đo khi tắt từng thành phần.

## 5.2. Timeout và thử lại theo đường gọi

Mỗi đường gọi có timeout riêng. Route thường của Envoy chờ 15 s, dài hơn thời gian service cần để tự trả lỗi có `code`. Route kiểm tra sống và route công khai nhẹ chờ 2 s và 5 s để trả lời nhanh. Khi cơ sở dữ liệu mất, hai route này hết giờ trước khi `energy` kịp trả 503, nên Envoy trả 504 `gateway_timeout` (Bảng 5.2).

| Đường gọi | Timeout | Thử lại | Lý do |
|---|---|---|---|
| Envoy tới service, route thường | 15 s | 1 lần cho `GET` khi lỗi kết nối hoặc bị reset | Gửi lại `GET` không đổi dữ liệu |
| Envoy tới `/api/v1/health` | 2 s | Không | Kiểm tra sống phải trả lời nhanh |
| Envoy tới route công khai nhẹ và route của `notification` | 5 s | 1 lần cho `GET` của `notification` | Danh mục tỉnh, danh sách nhà mẫu, preflight CORS, thông báo |
| Envoy tới route chậm | 20 s tạo khách, 15 s làm mới hoặc đăng xuất khách, 10 s đặt lại mật khẩu, 30 s `copilot`, 90 s ghi âm, 120 s xóa lịch sử | Không | Các bước này gọi Keycloak, mô hình ngôn ngữ hoặc tính lại hóa đơn |
| Envoy tới `ext_authz` của `account` | 2 s | Không | Hỏi quyền nằm trên mọi yêu cầu |
| Envoy tới luồng SSE của `copilot` | Không giới hạn tổng, nghỉ tối đa 150 s cho chat, 60 s cho kết quả hành động và giọng nói | Không | Một lượt chat có thể dài |
| Envoy tới `/energy/stream` (SSE) | Không giới hạn tổng, nghỉ tối đa 300 s | Không | Luồng số đo trực tiếp mở lâu |
| `account` tới `energy`, `copilot` | 2 s | 2 lần | Mặc định của `ServiceClient` |
| `account` tới `notification` | 2 s | 1 lần | Mỗi bước saga có `Idempotency-Key` |
| `notification` tới `account`, `energy` | 2 s | 2 lần | Hỏi địa chỉ, quyền người nhận và số liệu tổng kết tuần |
| `energy` tới `account` | 2 s | 2 lần | Hỏi thành viên của nhà, nhớ kết quả 30 s |
| `copilot` tới công cụ ở `energy` | 30 s, công cụ ghi 130 s | Không | Thử lại một lệnh ghi 130 s sẽ vượt giới hạn nghỉ 150 s của Envoy |
| `copilot` tới `text2sql` (luồng SSE) | 120 s | Không | Gọi bằng `httpx`, chưa qua `ServiceClient` (mục 7.4) |
| `copilot` tới `notification`, `account` | 10 s | 2 lần | Đổi tùy chọn và đọc hồ sơ |
| `energy` tới `text2sql` | 120 s | Không | Mỗi lần gọi mô hình tốn tiền và không lặp lại được kết quả |
| `text2sql-worker` tới `energy` | 30 s | Không | Vòng đồng bộ sau sẽ kéo tiếp từ mốc cũ |
| `notification` tới máy chủ SMTP | 20 s | Theo hàng gửi | Thư chạy ngoài giao dịch |

Bảng 5.1. Timeout và thử lại của các đường gọi chính.

Lượt thử lại của `ServiceClient` cách nhau 0,2 s rồi 0,4 s. Hàng gửi của `notification` thử lại sau 1, 5 rồi 30 phút. Sau 5 lần thất bại, dòng chuyển sang `DEAD` và không gửi nữa.

## 5.3. Circuit breaker và bulkhead

Khi một service treo, mỗi lời gọi tới nó phải chờ hết timeout. Nếu nhiều yêu cầu cùng chờ, bên gọi hết kết nối và chậm theo. `ServiceClient` có hai cơ chế chặn chuyện này, áp riêng cho từng đích gọi.

Hình 5.1 cho thấy ba trạng thái của breaker và điều kiện chuyển giữa chúng.

![Hình 5.1. Ba trạng thái của circuit breaker](img/breaker-states.png)

Circuit breaker [12] có ba trạng thái:

- **Đóng.** Lời gọi đi bình thường. Mỗi lỗi hạ tầng cộng một vào bộ đếm, mỗi lần thành công hoặc 4xx đưa bộ đếm về 0.
- **Mở.** Sau 5 lần thử hỏng liên tiếp, tính cả lượt thử lại, breaker mở trong 30 giây. Lời gọi trả `503 <tên>_unavailable` ngay, kèm `Retry-After`, không gửi gì tới đích.
- **Nửa mở.** Hết 30 giây, đúng một lời gọi được thử. Thành công thì breaker đóng lại. Thất bại thì breaker mở thêm 30 giây. Trong lúc lời gọi thử đang chạy, mọi lời gọi khác nhận 503 với `Retry-After: 1`.

Bulkhead [13] giới hạn 32 lời gọi cùng lúc tới một đích bằng một `asyncio.Semaphore`. Lời gọi thứ 33 không xếp hàng mà nhận 503 ngay. Một đích chậm vì vậy chỉ giữ được tối đa 32 kết nối của bên gọi, phần còn lại vẫn phục vụ các đích khác.

Envoy cũng đặt ngưỡng `circuit_breakers` cho mỗi cluster, gồm 256 kết nối, 128 yêu cầu chờ và 256 yêu cầu đang xử lý [14]. Nhóm không bật `outlier_detection` của Envoy. Mỗi cluster chỉ có một máy chủ, nên loại máy duy nhất ra khỏi danh sách cũng chẳng còn máy nào để chuyển tới.

## 5.4. Health check và tự khởi động lại

Mỗi service HTTP có `GET /api/v1/health`. Route này chạy `SELECT 1` trên cơ sở dữ liệu của chính service, nên khi cơ sở dữ liệu dừng thì service báo không khỏe. Docker Compose gọi route này mỗi 10 giây làm healthcheck. Các tiến trình nền không mở cổng HTTP như `insight`, `nilm`, `replay` và `text2sql-worker` ghi tệp `/tmp/heartbeat` sau mỗi vòng chạy. Healthcheck của chúng kiểm tệp được ghi trong 5 tới 15 phút gần nhất, tùy chu kỳ của từng tiến trình.

Compose dùng các healthcheck này theo hai cách. Thứ nhất, 28 điều kiện `depends_on: condition: service_healthy` bảo đảm một service chỉ khởi động sau khi cơ sở dữ liệu, RabbitMQ và Keycloak đã sẵn sàng. Thứ hai, 20 container đặt `restart: unless-stopped`, nên tiến trình nào thoát vì mất cơ sở dữ liệu sẽ được Docker chạy lại. Hai container `seed` và `analytics-setup` chỉ chạy một lần nên đặt `restart: "no"`.

Qua Envoy chỉ có `GET /api/v1/health` của `energy`. Health của các service khác chỉ gọi được trong mạng nội bộ.

## 5.5. Số đo khi tắt từng thành phần

### Cách đo

Script `docs/course/soa/api/fault_m7.sh` tắt một container bằng `docker stop`, gọi sáu route qua Envoy mười lần mỗi route, rồi bật container lại và gọi tiếp. Token là của tài khoản khách, không dùng tài khoản thật. Lần đo này chạy ngày 18/12/2026 trên mã ở commit `7e462ce`.

| Route | Tắt `account` | Tắt `db` của `energy` | Tắt `energy` | Tắt `copilot-db` | Tắt `text2sql` |
|---|---|---|---|---|---|
| `GET /health` (công khai) | 200, 0,009 | 504, 2,006 | 503, 0,005 | 200, 0,009 | 200, 0,010 |
| `GET /homes/provinces` (công khai) | 200, 0,011 | 504×6 và 503×4, 5,003 | 503, 0,005 | 200, 0,010 | 200, 0,011 |
| `GET /energy/overview` | 503, 0,005 | 503, 3,892 | 503, 0,019 | 200, 0,051 | 200, 0,059 |
| `GET /users/me` | 503, 0,005 | 200, 0,021 | 200, 0,022 | 200, 0,021 | 200, 0,022 |
| `GET /notifications` | 503, 0,005 | 200, 0,023 | 200, 0,023 | 200, 0,022 | 200, 0,022 |
| `GET /copilot/conversations` | 503, 0,005 | 200, 0,422 | 200, 0,276 | 503, 3,891 | 200, 0,032 |

Bảng 5.2. Mã trả về và trung vị thời gian (giây) qua Envoy khi tắt từng thành phần, mỗi ô 10 lần gọi, đo ngày 18/12/2026.

Sau khi bật lại `account`, `db` hoặc `copilot-db`, cả sáu route trả 200. Với `energy` và `text2sql`, script kiểm lại bằng câu hỏi dữ liệu, trả 200.

Đọc bảng theo từng cột:

- **Tắt `account`.** Mọi route cần đăng nhập trả 503 trong 5 ms, vì `ext_authz` không có câu trả lời và Envoy từ chối thay vì cho qua. Route công khai vẫn 200. Đây là cái giá của lựa chọn ở mục 2.5.
- **Tắt `db` của `energy`.** `energy` trả 503 `database_unavailable` sau khoảng 3,9 s. Route 2 s và 5 s hết giờ trước, nên Envoy trả 504. Lúc đo, 504 này còn là văn bản thuần của Envoy. Nhóm đã thêm `gateway_timeout` vào `local_reply_config` và kiểm lại cùng ngày. Route hết giờ trả 504 `{"code": "gateway_timeout", ...}` sau 2,0 s. `account`, `notification` và `copilot` vẫn 200.
- **Tắt `energy`.** Chỉ route của `energy` lỗi. Danh sách hội thoại của `copilot` vẫn mở được. Trên bản ngày 03/12, route này còn 2 lần 503 trên 10, nay là 10 lần 200.
- **Tắt `copilot-db`.** Chỉ `copilot` trả 503, các service khác không bị ảnh hưởng.
- **Tắt `text2sql`.** Không route nào qua Envoy bị ảnh hưởng. Sau khi bật lại, `text2sql` trả lời câu hỏi dữ liệu với mã 200.

Khi tắt `energy`, `text2sql` vẫn trả lời câu hỏi dữ liệu với mã 200 sau 23,0 giây. Nó đọc bản sao dữ liệu tổng hợp trong `text2sql-db`, không gọi `energy`.

### Trước và sau khi tách service

Ngày 02/12/2026, trước khi tách service, nhóm đo cùng loại kịch bản trên bản một API.

| Kịch bản | Bản một API | Bản năm service |
|---|---|---|
| Tắt TimescaleDB | Đo 02/12: mọi route kể cả `/users/me` trả 500 văn bản thuần sau 3,9 s. Tiến trình `replay`, `insight`, `nilm` thoát | Đo 18/12: chỉ route của `energy` lỗi, với 503 hoặc 504. Route của `account`, `notification`, `copilot` vẫn 200 |
| Keycloak treo khi xóa tài khoản | Đo 02/12: 503 sau 10,0 s. Dữ liệu đã xóa một phần, tài khoản Keycloak còn, người dùng phải tự gọi lại | Đo 03/12: 202 kèm `saga_id` sau 8,0 s. Token cũ nhận 409. Saga tự hoàn tất khoảng 2 phút sau khi Keycloak chạy lại |
| Tắt máy chủ SMTP | Theo mã: thư gửi trong giao dịch tính cảnh báo, giữ khóa dòng tới 20 s | Đo 03/12: `POST /notifications/test` trả 202 sau 0,05 s. Thư ở `PENDING` rồi `SENT` sau lần thử lại đầu tiên, 1 phút sau khi SMTP chạy lại |

Bảng 5.3. Cùng kịch bản lỗi trước và sau khi tách service.

Hai dòng cuối của Bảng 5.3 đo ngày 03/12/2026. Mã của saga và hàng gửi thư không đổi từ ngày đó tới commit `7e462ce`.

### Sự kiện khi RabbitMQ hoặc bên nhận dừng

| Kịch bản | Trong lúc lỗi | Sau khi bật lại |
|---|---|---|
| Tắt RabbitMQ rồi mở một cảnh báo | Sự kiện nằm trong `tb_outbox` của `energy`, 1 dòng chưa phát. `notification` chưa có dòng nào | Outbox còn 0 dòng chưa phát. `notification` có đúng 1 dòng, không trùng |
| Tắt `notification` rồi mở một cảnh báo | Queue `notification.alerts` giữ 1 tin. Mọi DLQ trống | `notification` có đúng 1 dòng, không trùng |

Bảng 5.4. Sự kiện không mất khi broker hoặc bên nhận dừng, đo ngày 18/12/2026.

Dòng `notification` ở cả hai kịch bản có trạng thái `SKIPPED` vì tài khoản khách chưa đồng ý nhận email. Điều cần kiểm ở đây là sự kiện tới đúng một lần, không phải thư được gửi.

Với DLQ, script `services/core/scripts/demo_dlq.py` gửi một tin mà bên nhận luôn từ chối. RabbitMQ giao tin đó 6 lần, gồm lần đầu và 5 lần giao lại, rồi chuyển sang `<queue>.dlq`. Các tin sau tin lỗi vẫn được xử lý bình thường.

### Circuit breaker trên service bị treo

Script `docs/course/soa/api/fault_breaker.sh` dùng `docker pause` để làm `energy` treo, rồi gọi từ trong container `copilot` qua `ServiceClient`. `docker pause` giữ kết nối mở mà không trả lời, nên mỗi lời gọi phải chờ hết timeout. Script đặt thời gian mở của breaker là 10 giây thay cho 30 giây để rút ngắn phép đo. Phép bulkhead đặt giới hạn 4 thay cho 32 và tắt thử lại, để thấy rõ lời gọi bị từ chối.

| Pha | Mã | Thời gian |
|---|---|---|
| `energy` khỏe, 5 lời gọi | 200 | 7 đến 37 ms |
| Treo, lời gọi 1 | 504 `energy_timeout` | 6,6 s, gồm 3 lần thử |
| Treo, lời gọi 2 | 504 `energy_timeout` | 4,2 s, dừng thử khi breaker vừa mở |
| Treo, lời gọi 3 đến 5 | 503 `energy_unavailable` | 0 ms |
| Sau 10 s, lời gọi thử ở trạng thái nửa mở | 504 `energy_timeout` | 2,0 s, rồi breaker mở lại |
| Lời gọi kế tiếp | 503 `energy_unavailable` | 0 ms |
| Tắt breaker, 3 lời gọi | 504 `energy_timeout` | 6,6 s mỗi lần |
| Bulkhead giới hạn 4, 10 lời gọi cùng lúc | 4 lần 504, 6 lần 503 | 2,0 s và 0 ms |
| Sau `docker unpause` | 200 | 6 đến 9 ms, breaker đóng ngay ở lời gọi đầu |

Bảng 5.5. Circuit breaker, nửa mở và bulkhead khi `energy` treo, đo ngày 18/12/2026.

Breaker đổi lời gọi thứ ba trở đi từ chờ 6,6 giây sang lỗi ngay trong 0 ms. Không có breaker, mỗi lời gọi tới `energy` đang treo đều mất 6,6 giây, gồm ba lần thử, mỗi lần 2 giây, cộng thời gian chờ giữa các lần.

Phép đo ngày 09/12 trên image cũ cho thấy lời gọi thử ở trạng thái nửa mở vẫn thử lại đủ ba lần và mất 6,6 giây. Nhóm sửa để lời gọi thử chỉ chạy một lần (commit `04255f2`), nên nay nó mất 2,0 giây.
