# Chương 4. Độ tin cậy và xử lý lỗi

Chương này nêu cách hệ thống phân biệt các loại lỗi, timeout và thử lại của từng lời gọi, breaker, cách Wappi xử lý lỗi, cách ghi dữ liệu an toàn khi chạy lại, và điều xảy ra khi một thành phần dừng. Số đo nằm ở `docs/course/soa/api/fault-results.md`; chương 5 trình bày giao thức đo. Saga xóa tài khoản và luồng sự kiện ở chương 8.

## 4.1 Ba loại lỗi

| Loại | Nghĩa | Hệ thống trả |
|---|---|---|
| Lỗi của người gọi | Dữ liệu sai, thiếu quyền, vi phạm quy tắc nghiệp vụ | 4xx, giữ nguyên khi đi qua service khác; không thử lại, không tính vào breaker |
| Bên kia không với tới được | Từ chối kết nối, 5xx, database mất | 503 `<tên>_unavailable`, kèm `Retry-After` |
| Bên kia chậm | Quá timeout | 504 `<tên>_timeout` |

`ServiceClient` (`libs/wattprint_common/wattprint_common/http.py`) là cách duy nhất một service gọi service khác. Nó áp ba quy tắc trên. Database mất cũng thành 503 `database_unavailable` có `Retry-After` (`wattprint_common/exceptions.py`), không còn là 500 văn bản thuần như trước khi tách (K6). Lỗi do Envoy sinh dùng thân `{code, message}` khác thân `{detail, code}` của service; hệ quả cho client ở chương 7.

## 4.2 Timeout và thử lại của từng lời gọi

| Lời gọi | Timeout | Thử lại | Khi lỗi |
|---|---|---|---|
| Envoy tới account (`ext_authz`) | 2 s | Không | 503, mọi route đăng nhập |
| Envoy tới service | 2 đến 30 s theo route; SSE chỉ có timeout nhàn rỗi 150 s hoặc 300 s | Một lần, chỉ route GET, chỉ lỗi kết nối | 503, 504 |
| Service tới service (mặc định) | Nối 0,5 s, tổng 2 s | 2 lần cho GET hoặc POST có `Idempotency-Key` (account tới notification: 1) | 503, 504; breaker mở 30 s sau 5 lỗi |
| Energy hỏi account mức chi tiết, chủ nhà | Như trên, nhớ 30 s | Như trên | Đóng: mức `daily`, không ai là chủ |
| Copilot tới công cụ của energy | Nối 1 s, tổng 30 s; ghi 130 s | 1 lần, chỉ lời ghi có khóa | Công cụ báo lỗi, chat vẫn trả lời |
| LLM (OpenRouter) | 20 s, nối 5 s | Không lặp; chuyển provider nếu chưa có chữ | 503 `copilot_unavailable`; luồng đã mở thì 200 và sự kiện `error` |
| Bộ lọc an toàn | 10 s, nối 5 s | Không | Câu hỏi đi qua |
| Text2sql (copilot, energy) | 120 s | Không | Công cụ báo lỗi, không đổi thành 503 hay 504 |
| OpenWeather | 5 s | Không | 503 `weather_unavailable` |
| Keycloak: JWKS ở Envoy, ở account | 5 s | Không | 401 hoặc 503 |
| Keycloak: khách demo, saga | 10 s | Quét lại, backoff 1 phút đến 1 giờ | 503 `demo_unavailable`; saga chờ, trả 202 |
| SMTP | 20 s | Sau 1, 5, 30 phút, tối đa 5 lần | `DEAD` |
| Telegram | 5 s | Cùng hàng gửi với thư | Như trên |

Nguồn từng ô, theo số dòng: `requirement-map.md`, bảng "Độ tin cậy". Địa chỉ của mọi service lấy từ biến môi trường (`ACCOUNT_URL`, `ENERGY_URL`, `NOTIFICATION_URL`, `COPILOT_URL`, `TEXT2SQL_URL`). Riêng địa chỉ upstream của Envoy viết cứng trong `envoy.yaml`.

## 4.3 Breaker và bulkhead

Mỗi đích của `ServiceClient` có một breaker và một giới hạn đồng thời.

| Cơ chế | Cách làm | Mặc định |
|---|---|---|
| Breaker | Mở sau số lỗi liên tiếp (từ chối kết nối, timeout, 5xx), trả 503 ngay; hết thời gian mở thì cho một lời gọi thử, các lời gọi khác chờ | 5 lỗi, mở 30 s |
| Bulkhead | `asyncio.Semaphore`; đầy thì từ chối 503 chứ không xếp hàng | 32 lời gọi đồng thời mỗi đích |
| Bulkhead ở gateway | Mỗi cluster tối đa 256 yêu cầu đang chạy, 128 chờ (`envoy.yaml`, `circuit_breakers`) | |

Hành vi 4xx, 5xx, nối, timeout, breaker và bulkhead được kiểm bằng `services/core/tests/test_http_client.py`. Lời gọi tới LLM, text2sql và Keycloak không đi qua `ServiceClient`, nên không có breaker; chúng có timeout riêng (mục 4.2).

## 4.4 Chat Wappi khi LLM hoặc text2sql lỗi

![Một lượt chat Wappi: copilot kiểm đồng ý, che dữ liệu cá nhân, hỏi LLM, lặp tối đa 4 lượt gọi công cụ, gọi energy cho 15 công cụ và text2sql khi dùng query_data với claim ký; lỗi LLM và text2sql được xử lý như trong khung](figures/wappi-sequence.svg)

*Hình 4.1. Một lượt chat Wappi và cách xử lý lỗi.*

| Lỗi | Hành vi | Đã đo |
|---|---|---|
| Dừng text2sql | Công cụ `query_data` báo lỗi; mô hình giải thích bằng lời. 15 lượt chat đều kết thúc bằng `done` | K1, bản một API |
| Text2sql treo | Công cụ chờ đúng 120 s (đo 120 016 ms), chat trả lời sau 127,1 s; các route khác không chậm lại | K2 |
| LLM từ chối khóa (401) | Sự kiện `error` mã `copilot_unavailable`, HTTP vẫn 200, không có lượt nào trả 503. Provider nghỉ 60 s nhưng `llm.stream` vẫn thử lại khi mọi provider đều nghỉ | K5 |
| Energy dừng | Text2sql vẫn trả lời (5 thiết bị) vì đọc bản đọc của nó: 29,0 s trước, 34,7 s khi energy dừng, 21,2 s sau | M7 |

Điều chưa có: lỗi text2sql và LLM sau khi luồng đã mở không thành 503 hay 504, vì mã HTTP đã gửi. Kết quả `query_data` thành công chưa đo được ở K1 và K2 vì máy đo lúc đó chưa đăng ký kết nối; phép đo "Energy dừng" ở M7 là một câu trả lời `answered` thật.

## 4.5 Ghi dữ liệu an toàn khi chạy lại

| Chỗ | Cơ chế |
|---|---|
| Nạp số đo (energy) | `INSERT ... ON CONFLICT (series_id, ts) DO NOTHING`; mỗi lần gọi ghi `tb_ingest_batch` với `rows_in = rows_new + rows_dup + rows_bad` |
| Phát sự kiện | `tb_outbox` ghi cùng giao dịch với thay đổi; vòng nền phát có xác nhận (publisher confirm) rồi đánh dấu; dòng cũ hơn 7 ngày bị xóa |
| Nhận sự kiện | `tb_processed_message` ghi cùng giao dịch với tác dụng; cùng `event_id` đến hai lần thì lần hai bỏ qua |
| Hàng chết | Quá 5 lần giao thì vào `<queue>.dlq`; `services/core/scripts/replay_dlq.py` phát lại |
| Lệnh xóa giữa các service | `Idempotency-Key = <saga_id>:<service>`, lưu ở `tb_idempotency`; lần gọi lại thấy `running` hoặc `done` |
| Gửi thư | Hàng gửi có thuê (lease 60 s, dài hơn SMTP 20 s) và đếm `attempts`; không gửi hai lần khi một worker chết giữa chừng |

## 4.6 Kiểm sống và khởi động

| Chỗ | Cách làm |
|---|---|
| `/api/v1/health` | Mỗi service chạy `SELECT 1`, nên báo đúng khi database chết |
| Compose | 24 điều kiện `depends_on` kiểu `service_healthy`: Envoy chờ api, account, copilot, notification; service chờ database và RabbitMQ |
| Khởi động lại | 20 container có `restart: unless-stopped`. Ba worker của energy thoát khi mất database và tự dậy lại (đo ở K6) |
| Broker | Consumer của mọi service nối lại với backoff đến 30 s; broker chết chỉ làm chậm consumer, không làm chết service |
| Migration | Mỗi service chạy Alembic của mình trước khi nhận yêu cầu |

## 4.7 Một thành phần dừng thì sao

Đo sau khi tách, mọi yêu cầu qua Envoy, 10 mẫu mỗi route mỗi trạng thái. Ô ghi mã và trung vị (giây). Bảng đầy đủ ở `fault-results.md`.

| Route | Tắt account | Tắt copilot-db | Tắt db của energy | Tắt api (energy) |
|---|---|---|---|---|
| `GET /health` (energy) | 200, 0,006 | 200, 0,005 | 504, 2,004 | 503, 0,003 |
| `GET /homes/provinces` (công khai) | 200, 0,006 | 200, 0,007 | 504 và 503, 5,002 | 503, 0,003 |
| `GET /energy/overview` | 503, 0,003 | 200, 0,027 | 503, 3,874 | 503, 0,009 |
| `GET /users/me` | 503, 0,003 | 200, 0,013 | 200, 0,012 | 200, 0,012 |
| `GET /notifications` | 503, 0,003 | 200, 0,013 | 200, 0,012 | 200, 0,012 |
| `GET /copilot/conversations` | 503, 0,003 | 503, 3,883 | 503 ba lần, 200 bảy lần, 0,013 | 503 hai lần, 200 tám lần, 0,014 |

Đọc bảng: lỗi một database chỉ làm hỏng service sở hữu nó. Trước khi tách (K6), tắt TimescaleDB làm mọi route trả 500 văn bản thuần, kể cả `/users/me`. Tắt account là ngoại lệ: mọi route đăng nhập 503 ngay, vì `ext_authz` hỏi account ở mỗi yêu cầu, nhưng route công khai của energy vẫn 200.

Bất đồng bộ.

| Kịch bản | Trong lỗi | Sau khi bật lại |
|---|---|---|
| Tắt RabbitMQ, phát một cảnh báo | Sự kiện nằm ở `tb_outbox` (1 dòng chưa phát), notification chưa có dòng nào | Outbox về 0, đúng 1 dòng notification, không trùng |
| Tắt notification, phát một cảnh báo | Queue `notification.alerts` giữ 1 tin | Đúng 1 dòng notification, không trùng |
| Tắt SMTP, gửi thư thử | `POST /notifications/test` trả 202 sau 0,05 s; dòng `PENDING`; mọi route khác 200 | Lượt 1 `SENT` sau lần thử lại đầu (1 phút); lượt 2 hẹn lần sau 5 phút |

Keycloak treo khi xóa tài khoản: trước khi tách `DELETE /users/me` trả 503 sau 10 s và dữ liệu đã mất, người dùng phải gọi lại. Sau khi tách trả 202 kèm `saga_id` sau 8 s; saga đứng ở `NOTIFICATION_ERASED`, token cũ nhận 409, và sau `unpause` saga tự đến `DONE` trong khoảng 2 phút.

## 4.8 Điểm yếu độ tin cậy đã biết

| Điểm yếu | Hệ quả |
|---|---|
| Account là điểm hỏng chung của đường đăng nhập | Chết thì không ai dùng được ứng dụng; chưa có bản sao hay bộ nhớ đệm quyền ở Envoy |
| Copilot trả vài 503 khi energy dừng | Account hỏi energy mức chi tiết của nhà cho route copilot. Nguyên nhân của 503 (khác với đóng về `daily`) chưa kiểm |
| Lỗi LLM và text2sql sau khi luồng mở | Là sự kiện `error` hoặc kết quả công cụ lỗi, không phải 503 hay 504 |
| LLM: khi mọi provider đều nghỉ vẫn thử lại | Trạng thái nghỉ 60 s không làm lượt sau nhanh hơn (K5) |
| Luồng SSE `/energy/stream` khi database dừng | Đo trước khi tách: kết nối đóng không có sự kiện lỗi. Chưa đo lại sau khi tách |
| Địa chỉ upstream của Envoy viết cứng | Đổi tên service phải sửa `envoy.yaml` |
| Một bản Envoy, một bản mỗi service | Chưa có nhiều bản; bộ đếm giới hạn tốc độ (khách demo, mã mời, chat) nằm trong bộ nhớ từng tiến trình |
