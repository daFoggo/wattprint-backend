# Phụ lục

## A. Thuật ngữ

Chỉ gồm các từ dùng trong báo cáo.

| Thuật ngữ | Nghĩa trong báo cáo |
|---|---|
| API gateway | Một điểm vào duy nhất đứng trước các service, chỉ định tuyến và áp chính sách chung, không chứa luật nghiệp vụ |
| Envoy | Proxy dùng làm API gateway (chương 7) |
| `ext_authz` | Bộ lọc Envoy hỏi một service (account) xem yêu cầu có được phép không và gắn tiêu đề danh tính |
| REST, OpenAPI | Kiểu API dùng phương thức HTTP và mã trạng thái; chuẩn mô tả hợp đồng API bằng tệp JSON |
| SSE | Server-sent events. Server gửi nhiều sự kiện qua một kết nối HTTP mở, theo một chiều |
| JWT, JWKS | Token có chữ ký; tập khóa công khai của máy chủ danh tính để kiểm chữ ký |
| OIDC, PKCE | OpenID Connect, và cơ chế PKCE bảo vệ luồng đăng nhập bằng mã |
| Keycloak | Máy chủ danh tính mã nguồn mở: đăng nhập, phát token, quản lý tài khoản |
| Timeout | Thời gian tối đa chờ một lời gọi trước khi coi là lỗi |
| Idempotent | Thực hiện lại cùng một thao tác không đổi kết quả sau lần đầu |
| Circuit breaker | Bộ ngắt: sau lỗi liên tiếp, ngừng gọi một service một thời gian rồi mới thử lại |
| Bulkhead | Giới hạn số lời gọi đồng thời tới một đích để lỗi một đích không kéo cả hệ thống |
| Outbox, inbox | Bên phát ghi sự kiện vào `tb_outbox` cùng giao dịch với thay đổi; bên nhận ghi `tb_processed_message` cùng giao dịch với tác dụng |
| DLQ | Dead-letter queue. Hàng đợi chứa thông điệp giao quá 5 lần không xong |
| Queue quorum | Loại queue của RabbitMQ sao lưu theo đa số, có đếm số lần giao (`x-delivery-limit`) |
| Saga | Chuỗi bước qua nhiều service, mỗi bước có trạng thái; lỗi thì bù trừ hoặc chạy tiếp, không có giao dịch phân tán |
| Claim ký | `base64url(JSON {home_id, detail, exp}) . HMAC-SHA256`, sống tối đa 300 giây; cho text2sql đọc đúng một nhà |
| TimescaleDB, hypertable, continuous aggregate | Phần mở rộng PostgreSQL cho chuỗi thời gian; bảng tự chia chunk theo thời gian; view vật chất hóa tự làm mới (1 phút, 1 giờ, 1 ngày) |
| Khóa advisory | Khóa ứng dụng đặt trong PostgreSQL để chỉ một tiến trình chạy một việc |
| NILM | Non-intrusive load monitoring. Tách điện năng từng thiết bị từ số đo của công tơ tổng |
| REFIT | Bộ dữ liệu công khai về điện năng hộ gia đình, dùng làm số đo cho các nhà demo |
| Text2sql | Service biến câu hỏi tiếng Việt thành SQL chỉ đọc, chạy và trả bảng kết quả |
| Wappi | Tên trợ lý hỏi đáp của WattPrint |
| Owner, member, viewer | Chủ nhà, thành viên, người xem; vai trò trong `tb_home_member` |

## B. Bảng route của bốn service

58 route công khai và 4 route `/health`, lấy từ `docs/course/soa/api/openapi-*.json` xuất từ mã. Cột "4xx" là các mã khai trong OpenAPI, không kể 422. Route công khai (cột "Xác thực") không qua JWT và `ext_authz`. Route nội bộ (`/internal/*`) không có trong bảng, xem mục 3.7.

### B.1 account

| # | Phương thức | Đường dẫn | 4xx khai trong OpenAPI | Xác thực |
|---|---|---|---|---|
| 1 | `GET` | `/api/v1/health` | - | công khai |
| 2 | `GET` | `/api/v1/users/me` | 401, 403 | Bearer JWT |
| 3 | `DELETE` | `/api/v1/users/me` | 401, 403, 409 | Bearer JWT |
| 4 | `GET` | `/api/v1/users/me/consents` | 401, 403 | Bearer JWT |
| 5 | `PUT` | `/api/v1/users/me/consents/{purpose}` | 401, 403 | Bearer JWT |
| 6 | `GET` | `/api/v1/users/me/outbound` | 401, 403 | Bearer JWT |
| 7 | `GET` | `/api/v1/users` | 401, 403 | Bearer JWT |
| 8 | `GET` | `/api/v1/demo/homes` | - | công khai |
| 9 | `POST` | `/api/v1/demo/homes/{key}/view` | 401, 403, 404, 409 | Bearer JWT |
| 10 | `POST` | `/api/v1/demo/homes/{key}/guest` | 403, 404, 429 | công khai |
| 11 | `POST` | `/api/v1/homes/current/invites` | 401, 403, 404 | Bearer JWT |
| 12 | `POST` | `/api/v1/homes/invites/accept` | 401, 403, 404, 409, 429 | Bearer JWT |
| 13 | `GET` | `/api/v1/homes/current/members` | 401, 403, 404 | Bearer JWT |
| 14 | `PATCH` | `/api/v1/homes/current/members/{user_id}` | 401, 403, 404 | Bearer JWT |
| 15 | `DELETE` | `/api/v1/homes/current/members/{user_id}` | 401, 403, 404 | Bearer JWT |
| 16 | `DELETE` | `/api/v1/homes/current/membership` | 401, 403, 404 | Bearer JWT |

### B.2 energy

| # | Phương thức | Đường dẫn | 4xx khai trong OpenAPI | Xác thực |
|---|---|---|---|---|
| 1 | `GET` | `/api/v1/health` | - | công khai |
| 2 | `GET` | `/api/v1/homes/current` | 401, 404 | Bearer JWT |
| 3 | `PATCH` | `/api/v1/homes/current` | 401, 404, 403 | Bearer JWT |
| 4 | `GET` | `/api/v1/homes/current/privacy` | 401, 404 | Bearer JWT |
| 5 | `DELETE` | `/api/v1/homes/current/history` | 401, 404, 403 | Bearer JWT |
| 6 | `GET` | `/api/v1/homes/provinces` | - | công khai |
| 7 | `GET` | `/api/v1/energy/overview` | 401, 404 | Bearer JWT |
| 8 | `GET` | `/api/v1/energy/series` | 401, 404 | Bearer JWT |
| 9 | `GET` | `/api/v1/energy/stream` | 401, 404, 403 | Bearer JWT |
| 10 | `GET` | `/api/v1/energy/devices` | 401, 404 | Bearer JWT |
| 11 | `GET` | `/api/v1/energy/devices/{device_id}` | 401, 404 | Bearer JWT |
| 12 | `GET` | `/api/v1/energy/activity` | 401, 404, 403 | Bearer JWT |
| 13 | `GET` | `/api/v1/energy/weather` | 401, 404 | Bearer JWT |
| 14 | `GET` | `/api/v1/expected` | 401, 404, 403 | Bearer JWT |
| 15 | `GET` | `/api/v1/billing/current` | 401, 404 | Bearer JWT |
| 16 | `GET` | `/api/v1/billing/history` | 401, 404 | Bearer JWT |
| 17 | `GET` | `/api/v1/billing/forecast` | 401, 404 | Bearer JWT |
| 18 | `GET` | `/api/v1/billing/devices/forecast` | 401, 404 | Bearer JWT |
| 19 | `GET` | `/api/v1/insights/alerts` | 401, 404 | Bearer JWT |
| 20 | `PATCH` | `/api/v1/insights/alerts/{alert_id}` | 401, 404, 403 | Bearer JWT |
| 21 | `POST` | `/api/v1/insights/alerts/{alert_id}/feedback` | 401, 404, 403 | Bearer JWT |
| 22 | `GET` | `/api/v1/insights/cohort` | 401, 404 | Bearer JWT |
| 23 | `POST` | `/api/v1/insights/plans` | 401, 404, 409 | Bearer JWT |
| 24 | `GET` | `/api/v1/insights/plans/basis` | 401, 404 | Bearer JWT |
| 25 | `GET` | `/api/v1/insights/plans/history` | 401, 404 | Bearer JWT |
| 26 | `GET` | `/api/v1/insights/plans/current` | 401, 404 | Bearer JWT |
| 27 | `DELETE` | `/api/v1/insights/plans/current` | 401, 404 | Bearer JWT |
| 28 | `GET` | `/api/v1/insights/plans/{plan_id}` | 401, 404 | Bearer JWT |
| 29 | `GET` | `/api/v1/insights/watches` | 401, 404 | Bearer JWT |
| 30 | `POST` | `/api/v1/insights/watches` | 401, 404, 403, 409 | Bearer JWT |
| 31 | `DELETE` | `/api/v1/insights/watches/{watch_id}` | 401, 404, 403 | Bearer JWT |

### B.3 copilot

| # | Phương thức | Đường dẫn | 4xx khai trong OpenAPI | Xác thực |
|---|---|---|---|---|
| 1 | `GET` | `/api/v1/health` | - | công khai |
| 2 | `POST` | `/api/v1/copilot/chat` | 401, 404, 403, 429 | Bearer JWT |
| 3 | `GET` | `/api/v1/copilot/conversations` | 401, 404 | Bearer JWT |
| 4 | `DELETE` | `/api/v1/copilot/conversations` | 401, 404 | Bearer JWT |
| 5 | `GET` | `/api/v1/copilot/conversations/{conversation_id}` | 401, 404 | Bearer JWT |
| 6 | `PATCH` | `/api/v1/copilot/conversations/{conversation_id}` | 401, 404 | Bearer JWT |
| 7 | `DELETE` | `/api/v1/copilot/conversations/{conversation_id}` | 401, 404 | Bearer JWT |
| 8 | `PUT` | `/api/v1/copilot/messages/{message_id}/feedback` | 401, 404 | Bearer JWT |
| 9 | `POST` | `/api/v1/copilot/voice/transcribe` | 401, 404, 403, 413, 429 | Bearer JWT |
| 10 | `GET` | `/api/v1/copilot/messages/{message_id}/speech` | 401, 404, 403, 429 | Bearer JWT |

### B.4 notification

| # | Phương thức | Đường dẫn | 4xx khai trong OpenAPI | Xác thực |
|---|---|---|---|---|
| 1 | `GET` | `/api/v1/health` | - | công khai |
| 2 | `GET` | `/api/v1/users/me/preferences` | 401 | Bearer JWT |
| 3 | `PATCH` | `/api/v1/users/me/preferences` | 401 | Bearer JWT |
| 4 | `GET` | `/api/v1/notifications` | 401 | Bearer JWT |
| 5 | `POST` | `/api/v1/notifications/test` | 401, 409 | Bearer JWT |

## C. Các container trong compose

### C.1 Compose project wattprint (`docker-compose.yml`)

Mọi container có `restart: unless-stopped`.

| Service | Container | Image | Cổng |
|---|---|---|---|
| envoy | btl-wattprint-envoy | `envoyproxy/envoy:v1.34.1` | `${API_BIND}:21093` (mặc định 127.0.0.1) |
| api, replay, insight | btl-wattprint-api, -replay, -insight | Xây từ `services/core/Dockerfile` | api: `expose` 11093; hai worker không mở |
| nilm | btl-wattprint-nilm | `btl-wattprint-nilm` (cùng Dockerfile, có torch) | không mở |
| account | btl-wattprint-account | Xây từ `services/account/Dockerfile` | `expose` 11093 |
| copilot | btl-wattprint-copilot | Xây từ `services/copilot/Dockerfile` | `expose` 11093 |
| notification | btl-wattprint-notification | Xây từ `services/notification/Dockerfile` | `expose` 11093 |
| db | btl-wattprint-db | `timescale/timescaledb:2.31.0-pg18` | 127.0.0.1:21096 |
| account-db | btl-wattprint-account-db | `postgres:18-alpine` | 127.0.0.1:21112, nội bộ 11102 |
| copilot-db | btl-wattprint-copilot-db | `pgvector/pgvector:pg18` | 127.0.0.1:21113, nội bộ 11103 |
| notification-db | btl-wattprint-notification-db | `postgres:18-alpine` | không mở, nội bộ 11098 |
| rabbitmq | btl-wattprint-rabbitmq | `rabbitmq:4-management` | giao diện 127.0.0.1:21100 |
| keycloak, keycloak-db | btl-wattprint-keycloak, -keycloak-db | Keycloak 26.2, `postgres:18-alpine` | keycloak 127.0.0.1:21095 |
| mailpit | btl-wattprint-mailpit | `axllent/mailpit:v1.27.4` | 127.0.0.1:21099 |

### C.2 Container của text2sql (cùng `docker-compose.yml`)

| Service | Container | Image | Ghi chú |
|---|---|---|---|
| text2sql | btl-wattprint-text2sql | Xây từ `services/text2sql/Dockerfile` | Nhận câu hỏi kèm claim ký; trong mạng `http://text2sql:11093`, quản trị ở 127.0.0.1:21101; Envoy không route tới |
| text2sql-worker | btl-wattprint-text2sql-worker | Cùng image text2sql | Index ngữ nghĩa; kéo `/internal/export` từ energy mỗi `ANALYTICS_PULL_SECONDS` (mặc định 300 s) |
| text2sql-db | btl-wattprint-text2sql-db | `postgres:18-alpine` | Không mở, nội bộ 11105. Cấu hình, ngữ nghĩa và bản đọc (schema `analytics`, view `copilot_ro`) |
| qdrant | wattprint-qdrant | `qdrant/qdrant:v1.20.1` | Vector ngữ nghĩa, không mở |

## D. Biến môi trường chính

| Biến | Dùng bởi | Ý nghĩa |
|---|---|---|
| `GATEWAY_KEY` | Envoy, bốn service | Service tin tiêu đề danh tính chỉ khi `x-gateway-key` khớp; bắt buộc |
| `INTERNAL_SERVICE_KEY` | Envoy, bốn service | Khóa `X-Service-Key` của route `/internal/*`; bắt buộc |
| `TRUST_GATEWAY_HEADERS` | Bốn service | Bật đọc danh tính từ tiêu đề gateway |
| `KEYCLOAK_ISSUER`, `KEYCLOAK_AUDIENCE`, `KEYCLOAK_JWKS_URL` | Envoy, account | `iss`, `aud` của token; nơi lấy khóa. `aud` là `btl-wattprint-api` |
| `WATTPRINT_WEB_CLIENT_SECRET`, `DEMO_ADMIN_CLIENT_SECRET` | account | Tạo và xóa khách demo; một trong hai rỗng thì 503 |
| `ACCOUNT_URL`, `ENERGY_URL`, `NOTIFICATION_URL`, `COPILOT_URL` | Các service gọi nhau | Địa chỉ từ biến môi trường |
| `RABBITMQ_URL` | Bốn service | Rỗng thì không phát và không nhận sự kiện |
| `SAGA_WAIT_S`, `SAGA_SWEEP_S`, `SAGA_STALE_S` | account | 8 s chờ trong yêu cầu, quét 60 s, coi là treo sau 120 s |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | copilot | LLM của Wappi; khóa rỗng thì 503. Mặc định `openai/gpt-6-luna` |
| `COPILOT_LLM_TIMEOUT_S`, `COPILOT_LLM_COOLDOWN_S` | copilot | 20 s; nghỉ 60 s |
| `TEXT2SQL_URL`, `TEXT2SQL_CONNECTION_ID`, `TEXT2SQL_SERVICE_KEY` | copilot, energy | Địa chỉ, kết nối đã đăng ký, khóa xác thực API và ký claim |
| `TEXT2SQL_EXPORT_KEY` | energy, text2sql | Khóa riêng cho `/internal/export` |
| `OPENWEATHER_API_KEY` | energy | Thời tiết; rỗng thì `/energy/weather` trả 503 |
| `CONSENT_ENFORCED`, `RETENTION_TIERS` | Các service | Bắt buộc đồng ý; xóa dữ liệu theo bậc. Mặc định `false` |
| `SMTP_*`, `TELEGRAM_API_URL`, `FEEDBACK_TELEGRAM_TOKEN`, `FEEDBACK_TELEGRAM_CHAT` | notification | Gửi thư và Telegram |

Nguồn: `services/*/README.md`, `services/*/.../settings.py`, `services/core/app/config.py`, `docker-compose.yml`.

## E. Nguồn của các số liệu trong báo cáo

| Số liệu | Nguồn, ngày kiểm |
|---|---|
| 15, 30, 9, 4 route; 64 route của text2sql | `docs/course/soa/api/openapi-*.json`, đếm phương thức trong `paths`, 04/12/2026 |
| 5 service, 20 container, 24 điều kiện `service_healthy` | `docker-compose.yml`, đếm bằng grep, 04/12/2026 |
| 6, 6, 2, 40, 26 bảng ORM | Đếm `__tablename__` trong mã, 04/12/2026 |
| 64 revision của energy, một revision mỗi service khác | Đếm tệp trong `services/*/alembic/versions`, 04/12/2026 |
| 0 khóa ngoại, 0 SQL, 0 import chéo | `python services/core/scripts/check_ownership.py`, 04/12/2026 |
| 1281 passed, 4 skipped, 26 deselected | `AGENTS.md`, 04/12/2026; không chạy lại |
| 818, 93, 83, 42, 331, 29 hàm `test_` | Đếm bằng grep, 04/12/2026 |
| 60 request, 88 assertion, 0 lỗi | `docs/course/soa/api/newman-run.txt` |
| K1 đến K6, bảng M7 | `docs/course/soa/api/fault-results.md` (02/12 và 03/12/2026) |
| CI run 47285712441 xanh | `gh run list -R daFoggo/wattprint-backend`, 04/12/2026 |
| 15 công cụ năng lượng, 17 công cụ cho LLM | `services/copilot/copilot_service/energy_tool_specs.json`, cộng `query_data` và `search_documents` |
