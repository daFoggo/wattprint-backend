# Chương 5. Triển khai và kiểm thử

Chương này nêu cách đóng gói và chạy hệ thống, CI, các bộ test, bộ Postman và các phép thử lỗi. Số đo lấy từ `docs/course/soa/api/fault-results.md` và `newman-run.txt`.

## 5.1 Đóng gói bằng container

![Compose project wattprint chạy Envoy, bốn service backend cùng database riêng, RabbitMQ, Keycloak và mailpit. Cùng project đó chạy text2sql, worker, database riêng và Qdrant. Dashboard chạy ngoài compose](figures/deployment.svg)

*Hình 5.1. Triển khai: một compose project và dịch vụ ngoài.*

| Container | Image | Cổng |
|---|---|---|
| `btl-wattprint-envoy` | `envoyproxy/envoy:v1.34.1` | 21093, cổng công bố duy nhất của API |
| `btl-wattprint-api`, `-replay`, `-insight`, `-nilm` | Dockerfile `services/core` (nilm thêm torch CPU) | 11093 trong mạng, không công bố |
| `btl-wattprint-account`, `-copilot`, `-notification` | Dockerfile của từng service | Trong mạng, không công bố |
| `btl-wattprint-db` | `timescale/timescaledb:2.31.0-pg18` | 21096, chỉ loopback |
| `btl-wattprint-account-db`, `-copilot-db`, `-notification-db` | `postgres:18-alpine`, `pgvector/pgvector:pg18` | 21112 và 21113 trên loopback cho script máy chủ; notification-db không công bố |
| `btl-wattprint-rabbitmq` | `rabbitmq:4-management` | AMQP trong mạng, giao diện 21100 trên loopback |
| `btl-wattprint-keycloak`, `-keycloak-db` | Keycloak 26.2, `postgres:18-alpine` | 21095 |
| `btl-wattprint-mailpit` | `axllent/mailpit:v1.27.4` | 21099, hộp thư thử |
| `btl-wattprint-text2sql`, `-text2sql-worker`, `-text2sql-db`, `-qdrant` | Dockerfile `services/text2sql`, `postgres:18-alpine`, `qdrant/qdrant:v1.20.1` | text2sql: 21101 trên loopback (quản trị); còn lại không công bố |

Dashboard Next.js chạy ngoài compose. Trên máy chủ, nginx (`deploy/nginx`) kết thúc TLS và chuyển vào Envoy. Danh sách biến môi trường chính ở phụ lục D.

## 5.2 Chạy cả hệ thống

| Bước | Lệnh | Kết quả |
|---|---|---|
| 1 | Sao `.env.example` thành `.env`, điền khóa (`GATEWAY_KEY`, `INTERNAL_SERVICE_KEY` bắt buộc) | |
| 2 | `docker compose up --build -d` | Năm service, Envoy, RabbitMQ, Keycloak và các database chạy; mỗi service chạy Alembic của mình lúc khởi động |
| 3 | Seed nhà demo và bật `replay`, `nilm` | Công tơ phát số đo mỗi 5 giây; ước tính thiết bị theo sau khoảng 1 phút |
| 4 | `docker compose exec text2sql python -m text2sql_service.analytics_setup`, điền `TEXT2SQL_CONNECTION_ID` vào `.env` rồi `docker compose up -d api copilot` | Câu hỏi dữ liệu tự do chạy được |

Một lệnh dựng được toàn bộ backend, gồm cả text2sql; bước 4 chỉ đăng ký kết nối. Chi tiết: `README.md` mục "Cài đặt và chạy".

## 5.3 Tích hợp liên tục

`.github/workflows/ci.yml` có ba job chạy khi đẩy lên `main` hoặc mở pull request.

| Job | Việc |
|---|---|
| `lint` | `ruff check`, `ruff format --check`, `check_boundaries.py`, `check_ownership.py` |
| `test` | Dựng service container TimescaleDB và RabbitMQ, chạy toàn bộ `pytest` |
| `text2sql` | Dựng PostgreSQL 18 và Qdrant, `alembic upgrade head` và `alembic check`, chạy `pytest services/text2sql/tests` |

Lần chạy trên `main` gần nhất (ngày 04/12/2026, run 47285712441) xanh; lần đỏ ngày 03/12 do ba test contract phụ thuộc `.env` và hai test phụ thuộc môi trường đã được sửa. Newman không nằm trong CI.

## 5.4 Kiểm thử tự động

| Bộ | Số hàm `test_` (đếm bằng grep) | Phạm vi |
|---|---|---|
| `services/core/tests` | 818 | Energy: quyền, số đo, hóa đơn, insight, nilm, công cụ, `ServiceClient` |
| `services/copilot/tests` | 93 | Chat, bộ lọc, riêng tư, công cụ, consumer |
| `services/account/tests` | 83 | Authz, khách demo, mã mời, saga xóa |
| `services/notification/tests` | 42 | Hàng gửi, thử lại, consumer |
| `services/text2sql/tests` | 331 | SQL guard, che PII, claim, ingestion, chat |
| `libs` và `tests/contract` | 29 | Claim, cấu hình Envoy, OpenAPI, khớp đặc tả công cụ giữa copilot và energy |

Lần chạy đầy đủ gần nhất ghi trong `AGENTS.md`: 1281 passed, 4 skipped, 26 deselected, ngày 04/12/2026 (11 phút). Báo cáo này không chạy lại. Test dùng database `<db>_test`, `account_test`, `copilot_test` trên máy chủ test, không đụng dữ liệu phát triển. Test NILM cần torch chạy trong container `nilm`. Text2sql có bộ test riêng: `uv run --group text2sql pytest services/text2sql/tests` (313 passed, 18 skipped khi không có Qdrant và Postgres).

## 5.5 Bộ Postman

Bốn bộ ở `docs/course/soa/api/postman/`, mỗi bộ tạo một khách demo ở đầu và xóa ở cuối, đi qua gateway. Cần `CONSENT_ENFORCED=true`.

| Bộ | Request | Assertion | Lỗi |
|---|---|---|---|
| account | 15 | 23 | 0 |
| energy | 16 | 24 | 0 |
| copilot | 16 | 25 | 0 |
| notification | 13 | 16 | 0 |
| Tổng | 60 | 88 | 0 |

Mỗi bộ có ca lỗi nghiệp vụ, ví dụ khách thiếu bí mật nhận 403 `demo_forbidden`, nhà demo không có nhận 404 `demo_home_not_found`, gửi thư thử khi chưa đồng ý nhận 409 `no_email_consent`. Đầu ra thô: `newman-run.txt`. Lệnh chạy: `postman/README.md`.

## 5.6 Phép thử lỗi

Giao thức: dừng (`docker stop`) hoặc làm treo (`docker pause`) một container mỗi lần, đo mỗi route 10 đến 20 mẫu ở ba trạng thái (trước, trong lỗi, sau hồi phục) bằng `curl -w '%{http_code} %{time_total}'`, rồi bật lại. Token lấy từ luồng khách demo. Script sau khi tách: `api/fault_m7.sh <kịch bản>`.

Đợt một, ngày 02/12/2026, trước khi tách (một API).

| Mã | Lỗi | Kết quả chính |
|---|---|---|
| K1 | Dừng text2sql 77 s | 15 lượt chat đều `done`; công cụ báo lỗi; `energy/overview` trung vị 0,019 đến 0,021 s |
| K2 | Text2sql treo (`pause`) 131 s | Công cụ chờ 120 016 ms rồi báo lỗi; chat trả lời sau 127,1 s; route khác 200 |
| K3 | Dừng Keycloak 123 s | Token đã có khóa trong bộ nhớ vẫn 200; tạo khách 503 sau khoảng 3,9 s |
| K4 | Keycloak treo khi xóa tài khoản | 503 sau 10,0 s, dữ liệu đã mất; gọi lại sau `unpause` 204 sau 0,073 s |
| K5 | LLM từ chối khóa | Chat 200, sự kiện `error` sau khoảng 0,13 s, không có 503 |
| K6 | Dừng TimescaleDB 50 s | Mọi route 500 văn bản thuần sau khoảng 3,9 s; hồi phục sau 1,3 đến 2,8 s không khởi động lại api |

K6 đã được sửa trong mã (503 `database_unavailable`), và kết quả sau khi tách ở mục 4.7 cho thấy db của energy dừng không còn kéo account và notification.

Đợt hai, ngày 03/12/2026, năm service sau gateway, `CONSENT_ENFORCED=true`.

| Kịch bản | Kết quả (mục 4.7) |
|---|---|
| Tắt account, copilot-db, db của energy, api | Bảng mã và thời gian theo route |
| Tắt RabbitMQ, notification, SMTP | Không mất, không trùng thông báo |
| Tắt energy, hỏi text2sql | `answered`, 5 thiết bị |
| Keycloak treo khi xóa tài khoản | 202, saga tự đến `DONE` sau khoảng 2 phút |

Điều không đo: trạng thái `DEAD` sau 5 lần gửi cần hơn một giờ, nên chỉ có test `services/notification/tests/test_sending.py` phủ. Máy đo ở đợt một chưa đăng ký kết nối text2sql, nên K1 và K2 chưa có câu trả lời `query_data` thành công. Một phát hiện vận hành: container `notification` và `account` chạy image cũ thiếu consumer `notification.guest`; sau khi sửa mã hai service này phải build lại ảnh. Trên máy đo, `docker compose up --build` dừng ở lỗi quyền của bake, nên ảnh được build bằng `docker build -f services/<tên>/Dockerfile -t wattprint-<tên> .`.
