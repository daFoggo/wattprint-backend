# Kết quả thử nghiệm lỗi K1 đến K6

Đo ngày 02/12/2026 (giờ UTC trong bảng, giờ máy là UTC+7) trên stack đang chạy, compose project `wattprint` (tệp `docker-compose.yml`). Token lấy từ luồng khách demo (`POST /demo/homes/2/guest`), không dùng tài khoản thật. Đầu ra thô này là nguồn của các số trong chương 4, 5 và 6.

Quy ước:
- Cột "min / trung vị / max" tính bằng giây, từ `curl -w '%{http_code} %{time_total}'`.
- `GET /energy/overview`, `GET /users/me` và các route nhẹ: 20 mẫu mỗi trạng thái (cách nhau 0,5 đến 1 giây, không phải 5 giây như mục 5.6, để mỗi trạng thái đủ ngắn). Chat Wappi: 5 mẫu mỗi trạng thái vì mỗi lượt gọi LLM thật mất 7 đến 13 giây.
- Docker `stop`, `pause`, `unpause`, `start` chỉ trên một service mỗi lần. Mọi service đều đã khôi phục (mục cuối).

## Điều kiện nền đã phát hiện trước khi đo

Agent Text2SQL đang chạy nhưng **chưa đăng ký kết nối cơ sở dữ liệu**: `GET :11101/api/v1/database-connections` trả `[]`, và `POST /api/v1/text2sql/chat/stream` với `TEXT2SQL_CONNECTION_ID` của api trả 404 `Không tìm thấy connection.` (nhật ký của agent ghi `404 Not Found`). Bước 4 của mục 5.2 chưa được làm trên máy đo. Hệ quả: công cụ `query_data` đã lỗi (`ok=false`) ở trạng thái "trước". Phép thử K1 và K2 vì thế đo đúng phần thay đổi (agent chạy, treo, hoặc dừng), không đo được một câu trả lời `query_data` thành công. Tôi không đăng ký kết nối vì việc đó ghi vào dữ liệu của dự án agent, ngoài phạm vi được giao.

Nội dung kết quả công cụ không lưu trong database. Cột "công cụ" dưới đây là bản ghi `ai.ai_tool_call` (công cụ, `ok`, `duration_ms`) của đúng lượt chat.

## K1. Dừng agent Text2SQL (`docker stop ai-agent-superset-standalone-backend-1`)

Câu hỏi: "Dùng công cụ query_data để truy vấn SQL: ngày 28/11 nhà tôi dùng bao nhiêu kWh vào buổi tối từ 18h đến 22h?"

| Trạng thái | Thời điểm (UTC) | Chat: mã | Chat: min / trung vị / max (s) | Công cụ `query_data` (ok, duration_ms) | `energy/overview`: mã | `energy/overview`: min / trung vị / max (s) | Cảnh báo trong log api |
|---|---|---|---|---|---|---|---|
| Trước | 20:56:06 đến 20:57:05 | 200×5 | 7.03 / 7.10 / 10.81 | f,28; f,39; f,32; f,33; f,31 | 200×20 | 0.015 / 0.019 / 0.802 | không |
| Trong lỗi | 20:57:16 đến 20:58:27 | 200×5 | 7.55 / 10.29 / 12.80 | f,14; f,15; f,19; f,14; f,17 | 200×20 | 0.019 / 0.021 / 0.049 | không |
| Sau hồi phục | 20:58:42 đến 20:59:41 | 200×5 | 6.95 / 8.06 / 10.04 | f,282; f,33; f,31; f,31; f,32 | 200×20 | 0.017 / 0.019 / 0.036 | không |

- Cả 15 lượt chat kết thúc bằng sự kiện `done` (mã 200), mô hình giải thích bằng lời, ví dụ trong lỗi: "Hiện chưa truy vấn được dữ liệu vì dịch vụ SQL không phản hồi. Bạn có thể thử lại sau hoặc xem mục sử dụng theo giờ trong ứng dụng.".
- Dừng lúc 20:57:11 UTC, `docker start` lúc 20:58:28 UTC (dịch vụ ngừng 77 giây). Thời gian từ `docker start` đến `healthy`: 11.6 giây.
- Log api không có dòng cảnh báo cho lỗi này (công cụ bắt `httpx.HTTPError` và không ghi log).

## K2. Làm treo agent Text2SQL (`docker pause`)

| Mục | Giá trị |
|---|---|
| Pause / unpause (UTC) | 20:59:52 / 21:02:03 |
| Chat: mã, thời gian đến sự kiện cuối | 200, 127.1 s, sự kiện cuối `done` |
| Bản ghi công cụ (`ok`, `duration_ms`) | f, 120016 (120 giây chính xác 120 016 ms: đúng timeout 120 giây) |
| Câu trả lời | Hiện tôi chưa truy vấn được dữ liệu vì công cụ SQL đang lỗi. Bạn có thể thử lại sau trong ứng dụng. |
| `energy/overview` trong lúc chờ | 21 mẫu mỗi 5 giây, mã 200×21, min / trung vị / max 0.016 / 0.019 / 0.038 s |
| Sau `unpause` | `/openapi.json` của agent trả 200 0.005860. Trạng thái Docker ngay sau đó `running unhealthy` (healthcheck lỡ trong lúc pause), healthy khi kiểm lại ít giây sau |
| Log api | không có cảnh báo |

## K3. Dừng Keycloak (`docker stop wattprint-keycloak`)

Mỗi trạng thái: (a) `GET /users/me` với token A đã dùng trước đó, 20 mẫu. (b) Cùng route với token B chưa từng gửi tới api này, 20 mẫu. (c) `POST /demo/homes/2/guest`, 5 mẫu. (d) Token giả có `kid` lạ (`soa-unknown-kid`, chữ ký sai), 5 mẫu, để ép api đi lấy lại bộ khóa. Ở trạng thái "trước", (b) dùng lại token A. Token sống 900 giây.

| Trạng thái | (a) mã | (a) min / trung vị / max (s) | (b) mã | (b) min / trung vị / max (s) | (c) mã | (c) min / trung vị / max (s) | (d) mã | (d) min / trung vị / max (s) |
|---|---|---|---|---|---|---|---|---|
| Trước | 200×20 | 0.005 / 0.006 / 0.006 | 200×20 | 0.005 / 0.006 / 0.009 | 200×5 | 0.142 / 0.149 / 0.202 | 401×5 | 0.003 / 0.003 / 0.018 |
| Trong lỗi | 200×20 | 0.005 / 0.006 / 0.030 | 200×20 | 0.006 / 0.006 / 0.024 | 503×5 | 3.869 / 3.880 / 4.016 | 503×5 | 3.913 / 4.001 / 4.019 |
| Sau hồi phục | 200×20 | 0.005 / 0.006 / 0.010 | 200×20 | 0.006 / 0.006 / 0.030 | 200×5 | 0.153 / 0.167 / 0.188 | 401×5 | 0.003 / 0.003 / 0.041 |

- Trong lỗi, (c) trả `{"detail":"Demo guests unavailable","code":"demo_unavailable"}`. Log api: `demo guest: Keycloak failed: [Errno -2] Name or service not known` (xen kẽ `[Errno -5] No address associated with hostname`), vì container đã dừng nên tên `keycloak` không phân giải được.
- Trong lỗi, (d) trả 503 sau khoảng 4 giây. Thời gian này là thời gian phân giải tên thất bại, nhỏ hơn timeout 5 giây của `PyJWKClient`. Mã lỗi của thân phản hồi (d) tôi không ghi lại.
- Token A và token B đều được chấp nhận trong lúc Keycloak dừng, vì khóa ký nằm trong bộ nhớ đệm của tiến trình (cùng `kid`), kể cả token B chưa từng gửi tới api.
- Dừng 21:04:11, `docker start` 21:06:15 UTC (ngừng 123 giây). Từ `docker start` đến khi `/.well-known/openid-configuration` trả 200: 9.6 giây.

## K4. Keycloak treo khi xóa tài khoản (`docker pause wattprint-keycloak`)

Tài khoản dùng một lần là một khách demo (một user Keycloak thật, một dòng `tb_users`, một dòng `tb_home_member` vai trò `viewer`). Khách không phải chủ nhà nên không xóa nhà demo. Không dùng tài khoản thật. Có một lần đối chứng khi Keycloak khỏe.

| Bước | Mã, thời gian | `tb_users`, `tb_home_member` sau bước | User còn trong Keycloak |
|---|---|---|---|
| Đối chứng: `DELETE /users/me`, Keycloak khỏe | 204, 0.165 s | 0, 0 (trước: 1, 1) | không (trước: có) |
| Lần 1, Keycloak bị `pause` (21:08:35 UTC) | 503 `account_delete_unavailable`, 10.018641 s | 0, 0 (trước: 1, 1) | có (kiểm sau khi `unpause`) |
| Lần 2, sau `unpause` (21:08:49 UTC), cùng token | 204, 0.073267 s | 0, 0 | không |

- Từ `unpause` đến khi Keycloak trả 200: 1.2 giây.
- Log api: `account delete: Keycloak failed:` (chuỗi lỗi của timeout rỗng).

## K5. Nhà cung cấp LLM lỗi

Api riêng `wattprint-api-k5` (`docker run` từ ảnh `wattprint-api`, cùng mạng, cổng 127.0.0.1:11199, mã nguồn gắn chỉ đọc, `OPENROUTER_API_KEY` sai) đã dùng rồi xóa. Stack đang chạy không bị đổi khóa. Câu hỏi: "Chào Wappi, hôm nay nhà tôi dùng bao nhiêu điện?" Một token cho mọi lượt. Chỉ cấu hình một provider (OpenRouter).

| Lượt | Api | Mã HTTP | Thời gian (s) | Sự kiện cuối |
|---|---|---|---|---|
| Trước 1 | api chính (khóa đúng) | 200 | 12.928 | done |
| Trước 2 | api chính (khóa đúng) | 200 | 12.072 | done |
| Lần 1 | api K5 (khóa sai) | 200 | 0.474 | error |
| Lần 2 | api K5 (khóa sai) | 200 | 0.140 | error |
| Lần 3 | api K5 (khóa sai) | 200 | 0.127 | error |
| Lần 4 | api K5 (khóa sai) | 200 | 0.129 | error |
| Lần 5 | api K5 (khóa sai) | 200 | 0.136 | error |
| Sau 65 giây, lần 1 | api K5 | 200 | 0.339 | error |
| Sau 65 giây, lần 2 | api K5 | 200 | 0.119 | error |

- Sự kiện `error` mang `{"code":"copilot_unavailable","message":"LLM answered 401"}` và một `reply` rỗng. Mã HTTP là 200 vì luồng đã mở. **Không có lượt nào trả 503.**
- Log của api K5: mỗi lượt đều có một dòng `chat provider openrouter unavailable: LLM answered 401` và `copilot answer failed: LLM answered 401` (8 lượt, 8 cặp dòng). Tức là trạng thái nghỉ 60 giây không làm lượt sau nhanh hơn: khi mọi provider đều đang nghỉ, `llm.stream` vẫn thử lại chúng (`live = [...] or ready`, `llm.py:~105`).
- Lượt đầu chậm hơn các lượt sau (0,474 s so với 0,119 đến 0,339 s) vì kết nối tới OpenRouter chưa được mở, không vì trạng thái nghỉ.

## K6. Dừng TimescaleDB (`docker stop -t 2 wattprint-db`)

Chạy trên stack đang dùng (không có bản sao), ngừng 50 giây (dưới 60). Dừng 21:13:31, `docker start` 21:14:20 UTC. Mỗi route 20 mẫu ở trước và sau; trong lỗi chỉ được 2 mẫu mỗi route vì mỗi lần gọi mất khoảng 3,9 giây mới thất bại (khoảng 30 giây vòng đo).

| Route | Trước: mã | Trước: min / trung vị / max (s) | Trong lỗi: mã | Trong lỗi: min / trung vị / max (s) | Sau: mã | Sau: min / trung vị / max (s) |
|---|---|---|---|---|---|---|
| `health` | 200×20 | 0.004 / 0.005 / 0.006 | 500×2 | 3.867 / 3.932 / 3.997 | 200×20 | 0.005 / 0.005 / 0.009 |
| `demo/homes` | 200×20 | 0.007 / 0.008 / 0.011 | 500×2 | 3.863 / 3.864 / 3.865 | 200×20 | 0.007 / 0.008 / 0.015 |
| `homes/provinces` | 200×20 | 0.005 / 0.006 / 0.025 | 500×2 | 3.823 / 3.906 / 3.989 | 200×20 | 0.005 / 0.006 / 0.007 |
| `energy/overview` | 200×20 | 0.018 / 0.019 / 0.042 | 500×2 | 3.869 / 3.937 / 4.005 | 200×20 | 0.014 / 0.018 / 0.565 |
| `users/me` (token) | | | 500×1 | 3.869 / 3.869 / 3.869 | | |

- Đã sửa trong code (503 `database_unavailable`, thân JSON `{detail, code}`, có `Retry-After`), chưa đo lại.
- Mọi lỗi là 500 với thân văn bản `Internal Server Error` (không phải JSON `{detail, code}`, không phải 503). `/health` cũng 500 sau khoảng 3,9 giây: nó chạy `SELECT 1` nên báo đúng. Route công khai `/demo/homes` và `/homes/provinces` cũng cần database nên cũng 500.
- Log api trong cửa sổ đo: 2048 dòng không phải `INFO:` (chủ yếu traceback `ERROR:    Exception in ASGI application`).
- Luồng SSE `GET /energy/stream` mở trước khi dừng: nhận 200 và các sự kiện `reading` cách 7 giây, rồi kết nối **đóng không có sự kiện lỗi** ở giây 9.88 của kết nối, đúng lúc db dừng.
- Hồi phục: sau `docker start`, `/health` trả 200 sau 1.3 giây và `energy/overview` trả 200 sau 2.8 giây. Api không phải khởi động lại (`RestartCount=0`, `StartedAt` 18:29 UTC).
- Ba worker `replay`, `insight`, `nilm` **thoát khi mất db** và được `restart: unless-stopped` khởi động lại ngay sau khi db chạy (`StartedAt` 21:14:21 đến 21:14:24 UTC). Sau đó cả ba ở trạng thái Up.

## Khôi phục và kiểm tra sức khỏe cuối phép đo

Kiểm cuối ngày 02/12/2026 (21:16 UTC):

- `GET /api/v1/health` trả `{"status":"ok"}` 200.
- `wattprint-db` Up, `healthy`. `wattprint-keycloak-db` `healthy`. `wattprint-keycloak` Up, realm trả 200 (`/.well-known/openid-configuration`).
- `ai-agent-superset-standalone-backend-1` Up, `healthy`.
- `wattprint-api`, `wattprint-replay`, `wattprint-insight`, `wattprint-nilm` Up. Container tạm `wattprint-api-k5` đã xóa.
- Dữ liệu còn lại do phép đo tạo ra: các khách demo hết hạn sau 24 giờ và được `_purge` dọn (hai khách của K4 đã được xóa qua `DELETE /users/me`), các hội thoại của khách trong `ai.ai_conversation`.

# Sau khi tách service (M7, 03/12/2026)

Đo trên stack năm service sau gateway, image build từ mã hiện tại, `CONSENT_ENFORCED=true`. Script: `fault_m7.sh <kịch bản>` (mỗi lần dừng một container rồi bật lại). Mọi yêu cầu đi qua Envoy (`:11093`), 10 mẫu mỗi route mỗi trạng thái. "Trước" là số K ở trên (bản một API, 02/12) khi có kịch bản tương ứng. Trước lỗi và sau hồi phục, mọi route trong bảng trả 200 (trung vị 0,005 đến 0,06 s).

## Mã trả về trong lúc lỗi

Ô ghi mã và trung vị (giây).

| Route | Tắt account | Tắt copilot-db | Tắt db của energy | Tắt api (energy) |
|---|---|---|---|---|
| `GET /health` (energy) | 200, 0,006 | 200, 0,005 | 504, 2,004 | 503, 0,003 |
| `GET /homes/provinces` (công khai) | 200, 0,006 | 200, 0,007 | 504×6 503×4, 5,002 | 503, 0,003 |
| `GET /energy/overview` | 503, 0,003 | 200, 0,027 | 503, 3,874 | 503, 0,009 |
| `GET /users/me` | 503, 0,003 | 200, 0,013 | 200, 0,012 | 200, 0,012 |
| `GET /notifications` | 503, 0,003 | 200, 0,013 | 200, 0,012 | 200, 0,012 |
| `GET /copilot/conversations` | 503, 0,003 | 503, 3,883 | 503×3 200×7, 0,013 | 503×2 200×8, 0,014 |

- Tắt account: mọi route đăng nhập 503 ngay (chi phí đã nêu của `ext_authz`), route công khai của energy vẫn 200.
- Tắt copilot-db: chỉ copilot lỗi.
- Tắt db của energy: trước (K6) mọi route 500 văn bản thuần, kể cả `/users/me`; nay energy trả 503/504 còn account và notification vẫn 200.
- Copilot có vài 503 khi energy hoặc db của energy dừng: account hỏi energy mức chi tiết của nhà cho route copilot. Nguyên nhân của 503 (khác với đóng về `daily`) chưa kiểm.

## Luồng bất đồng bộ

| Kịch bản | Trong lỗi | Sau khi bật lại |
|---|---|---|
| Tắt RabbitMQ, phát một `energy.alert.opened` | sự kiện nằm ở `tb_outbox` (1 dòng chưa phát), notification 0 dòng | outbox 0, đúng 1 dòng notification (`SKIPPED` vì nhà thử không có người nhận), không trùng |
| Tắt notification, phát một cảnh báo | queue `notification.alerts` giữ 1 tin | đúng 1 dòng notification, không trùng |
| Tắt SMTP (mailpit) rồi gửi thư thử | `POST /notifications/test` 202 sau 0,05 s; dòng `PENDING`, `attempts=1`; mọi route khác 200 | lượt 1: `SENT` sau lần thử lại đầu (1 phút). Lượt 2: mailpit còn tắt ở lần thử lại đầu, `attempts=2`, hẹn tiếp sau 5 phút |

`DEAD` sau 5 lần cần hơn một giờ nên không đo trực tiếp; do test của `services/notification/tests/test_sending.py` phủ.

## Energy dừng, text2sql vẫn trả lời (sau M6)

Gọi agent từ container copilot với claim ký, câu hỏi "How many devices does this home have?".

| Trạng thái | Mã | Thời gian (s) | Kết quả |
|---|---|---|---|
| Trước | 200 | 29,0 | `answered`, 5 thiết bị |
| Energy dừng | 200 | 34,7 | `answered`, 5 thiết bị (bản đọc của agent) |
| Sau | 200 | 21,2 | `answered`, 5 thiết bị |

## Keycloak treo khi xóa tài khoản

| | Trước (K4) | Sau |
|---|---|---|
| `DELETE /users/me` | 503 sau 10,0 s, dữ liệu đã mất, người dùng phải tự gọi lại | 202 kèm `saga_id` sau 8,0 s |
| Trong lúc Keycloak treo | tài khoản Keycloak còn lại | saga ở `NOTIFICATION_ERASED`; token cũ nhận 409 |
| Sau `unpause` | cần người dùng gọi lại (204) | saga tự đến `DONE` trong khoảng 2 phút (vòng quét 60 s, treo quá 120 s) |

## Điều phát hiện khi đo

- Container `notification` và `account` đang chạy image cũ (không mount mã): thiếu consumer `notification.guest`. Phải build lại trước khi đo. Sau khi sửa mã của hai service này cần `up --build`.
- `docker compose up --build` trên máy này dừng ở lỗi quyền của bake (`additional privileges requested`); build bằng `docker build -f services/<tên>/Dockerfile -t wattprint-<tên> .`.

# M8: breaker, half-open và bulkhead trên container bị `pause` (09/12/2026)

Hai mục này thay cho phép đo breaker cũ: số "trước" và "sau" dưới đây đo cùng một kịch bản bằng `fault_breaker.sh <energy|text2sql>`, khác nhau ở image.

Phạm vi phải đọc cùng với số:

- Đây là lời gọi trực tiếp của `ServiceClient` (`libs/wattprint_common/wattprint_common/http.py`) từ container copilot tới `api:11093` hoặc `text2sql:11093`. Không đi qua Envoy.
- "Trước" là image build ngày 04/12/2026, chưa có bản sửa half-open (`04255f2`). Đó không phải là phép đo với breaker tắt. Cột "breaker tắt" là pha riêng của script (`fault_breaker.py`, `retries` giữ nguyên, breaker không bao giờ mở).
- `docker pause` không giống `docker stop`: pause làm kết nối treo tới timeout 2 s, stop cho `ConnectError` ngay (`baseline-fa.md` mục 4). Số giây dưới đây chỉ đúng với trường hợp treo.
- Script đặt `breaker_open_s = 10` (mặc định 30 s), nên half-open chờ 10 s.

| Pha (energy; text2sql giống hệt, lệch dưới 1 ms) | Trước (image 04/12) | Sau (image HEAD) |
|---|---|---|
| Khỏe | 200, 3-28 ms | 200, 3-19 ms |
| Pause, breaker bật, lời gọi 1 | 504, 6,6 s | 504, 6,6 s |
| Pause, breaker bật, lời gọi 2 | 504, 6,6 s (vẫn thử đủ 3 lần dù breaker đã mở) | 504, 4,2 s (dừng khi breaker mở) |
| Lời gọi 3 đến 5 | 503, 0 ms | 503, 0 ms |
| Half-open sau 10 s: một lần thử | 504, 6,6 s, rồi mở lại (503, 0 ms) | 504, 2,0 s, rồi mở lại (503, 0 ms) |
| Breaker tắt: 3 lời gọi | 504, 6,6 s mỗi lần | 504, 6,6 s mỗi lần |
| Bulkhead: 10 lời gọi đồng thời, `max_concurrent=4` | 4 lần 504 (2,0 s), 6 lần 503 (0 ms) | 4 lần 504 (2,0 s), 6 lần 503 (0 ms) |
| Sau `unpause` | 200, 5-8 ms, breaker đóng ngay | 200, 4-5 ms, breaker đóng sau 0,0 s |

Đọc bảng: bản sửa half-open làm hai dòng thay đổi (lời gọi 2: 6,6 s xuống 4,2 s; lần thử half-open: 6,6 s xuống 2,0 s). Các dòng còn lại không đổi vì không liên quan tới sửa đó. Breaker, bulkhead và hồi phục đã đúng ở image cũ.

Đầu ra thô (cùng thư mục `docs/work/2026-12-09-course-docs/`):

| Kịch bản | Trước | Sau |
|---|---|---|
| energy | `fault-energy-raw.txt` | `fault-energy-after-raw.txt` |
| text2sql | `fault-text2sql-before-raw.txt` | `fault-text2sql-after-raw.txt` |

Lệnh tái lập: `evidence.md`, mục "BE-5".

# Newman sau khi bật `CONSENT_ENFORCED=true` (09/12/2026)

Bốn bộ chạy lại với `api` và `account` đặt `CONSENT_ENFORCED=true` (`docker exec btl-wattprint-account printenv CONSENT_ENFORCED` trả `true`): account 23, energy 24, copilot 25, notification 16 assertion, 0 lỗi. Ba ca consent (`consent wappi=False`, `speak without consent`, `chat without consent -> 403 consent_required`) xanh. Đầu ra đầy đủ: `newman-run.txt`, qua Envoy `localhost:21093`.
# Đo lại trên HEAD `7e462ce` (18/12/2026)

Báo cáo môn SOA (`docs/course/soa/report/ch05-do-tin-cay.md`, Bảng 5.2, 5.4, 5.5) dùng các số dưới đây. Lệnh: `fault_m7.sh` cho các kịch bản tắt thành phần, `fault_breaker.sh energy` cho breaker và bulkhead. Đầu ra thô: `docs/work/2026-12-18-soa-report/fault-raw.txt` và `breaker-raw.txt`.

| Thành phần tắt | Route trả lỗi | Route vẫn 200 |
|---|---|---|
| `account` | Mọi route cần token: 503, 5 ms | `/health`, `/homes/provinces` |
| TimescaleDB (`db`) | `/health` 504 sau 2,0 s; `/homes/provinces` 504 hoặc 503; `/energy/overview` 503 | `/users/me`, `/notifications`, `/copilot/conversations` |
| `energy` (`api`) | Mọi route của energy: 503, 5 ms | Route của account, notification, copilot; text2sql vẫn trả lời (200, 23,0 s) |
| `copilot-db` | `/copilot/conversations` 503 | Các route còn lại |
| `text2sql` | Không route nào trong bộ đo | Mọi route; câu hỏi dữ liệu trả lại 200 sau khi bật lại |
| RabbitMQ | Không | Outbox giữ 1 sự kiện, phát xong sau khi bật lại |
| `notification` | Không | Queue `notification.alerts` giữ 1 tin, các DLQ đều 0 |

Breaker và bulkhead cho cùng kết quả với phép đo 09/12 ở mục trên: lời gọi 1 là 504 sau 6,6 s, lời gọi 2 là 504 sau 4,2 s, lời gọi 3 đến 5 là 503 sau 0 ms, half-open là 504 sau 2,0 s, bulkhead là 4 lần 504 và 6 lần 503.

Kịch bản SMTP không dùng được ngày này: `notification` trên máy đo gửi thư qua máy chủ SMTP ngoài (biến `SMTP_HOST` trong `.env`), nên tắt Mailpit không chạm tới đường gửi. Báo cáo giữ số ngày 03/12 cho kịch bản này.
