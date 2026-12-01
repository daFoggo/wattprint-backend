# Phụ lục

## A. Thuật ngữ

Chỉ gồm các từ dùng trong báo cáo.

| Thuật ngữ | Nghĩa trong báo cáo |
|---|---|
| API gateway | Một điểm vào duy nhất đứng trước các service, chỉ định tuyến và áp chính sách chung, không chứa luật nghiệp vụ |
| Envoy | Phần mềm proxy dự kiến dùng làm API gateway. Chưa triển khai (chương 7) |
| REST | Kiểu API dùng phương thức HTTP (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) và mã trạng thái để biểu diễn thao tác |
| OpenAPI | Chuẩn mô tả hợp đồng của một REST API bằng tệp JSON hoặc YAML |
| SSE | Server-sent events. Server gửi nhiều sự kiện qua một kết nối HTTP mở, theo một chiều |
| JWT | JSON Web Token. Token chứa các claim như `sub`, `iss`, `aud`, `exp`, có chữ ký |
| JWKS | Tập khóa công khai của máy chủ danh tính dùng để kiểm chữ ký JWT |
| OIDC, PKCE | OpenID Connect, và cơ chế PKCE (Proof Key for Code Exchange) bảo vệ luồng đăng nhập bằng mã |
| Keycloak | Máy chủ danh tính mã nguồn mở: đăng nhập, phát token, quản lý tài khoản |
| Claim `azp` | Client đã xin token. api chỉ nhận token của client trong `KEYCLOAK_CLIENT_IDS` |
| Timeout | Thời gian tối đa chờ một lời gọi trước khi coi là lỗi |
| Idempotent | Thực hiện lại cùng một thao tác không đổi kết quả sau lần đầu |
| Circuit breaker | Bộ ngắt: sau lỗi cứng, ngừng gọi dịch vụ một thời gian rồi mới thử lại |
| Bulkhead | Giới hạn tài nguyên theo nhóm lời gọi để lỗi một nhóm không kéo cả hệ thống |
| DLQ | Dead-letter queue. Hàng đợi chứa thông điệp xử lý mãi không được |
| Hoàn tác theo thứ tự ngược | Khi bước n hỏng, hủy tác dụng của các bước n-1 đến 1 theo thứ tự ngược |
| TimescaleDB | Phần mở rộng của PostgreSQL cho chuỗi thời gian |
| Hypertable | Bảng TimescaleDB tự chia thành các chunk theo thời gian |
| Continuous aggregate | View vật chất hóa của TimescaleDB, tự làm mới theo chính sách (ở đây: 1 phút, 1 giờ, 1 ngày) |
| Khóa advisory | Khóa do ứng dụng đặt trong PostgreSQL (`pg_try_advisory_lock`) để chỉ một tiến trình chạy một việc |
| Điểm kiểm (checkpoint) | Dòng ghi mốc thời gian đã xử lý xong, để lần chạy sau tiếp tục từ đó |
| NILM | Non-intrusive load monitoring. Tách điện năng từng thiết bị từ số đo của công tơ tổng |
| REFIT | Bộ dữ liệu công khai về điện năng hộ gia đình, dùng làm số đo cho các nhà demo |
| Text2SQL | Dịch vụ biến câu hỏi tiếng Việt thành SQL chỉ đọc, chạy và trả bảng kết quả |
| Wappi | Tên trợ lý hỏi đáp của WattPrint |
| Token phạm vi | Dòng `tb_scope_token` sống 5 phút, gắn nhà và mức chi tiết, cho Text2SQL đọc đúng dữ liệu một nhà |
| Mô-đun hóa (modular monolith) | Một ứng dụng chia mô-đun theo nghiệp vụ, mô-đun chỉ gọi nhau qua `api.py` |
| Owner, member, viewer | Chủ nhà, thành viên, người xem. Vai trò trong `tb_home_member` |

## B. Bảng route của api

57 route (57 thao tác trên 48 đường dẫn), lấy từ `GET http://localhost:11093/openapi.json` ngày 02/12/2026, lưu ở `docs/course/soa/api/openapi-wattprint-api.json`. Cột "Trạng thái" liệt kê mã phản hồi khai trong OpenAPI. Mô tả từng route có trong chính tệp OpenAPI.

| # | Phương thức | Đường dẫn | Trạng thái | Xác thực |
|---|---|---|---|---|
| 1 | `GET` | `/api/v1/health` | 200 | công khai |
| 2 | `GET` | `/api/v1/users/me` | 200 | Bearer JWT |
| 3 | `DELETE` | `/api/v1/users/me` | 204 | Bearer JWT |
| 4 | `GET` | `/api/v1/users/me/preferences` | 200 | Bearer JWT |
| 5 | `PATCH` | `/api/v1/users/me/preferences` | 200, 422 | Bearer JWT |
| 6 | `GET` | `/api/v1/users/me/consents` | 200 | Bearer JWT |
| 7 | `PUT` | `/api/v1/users/me/consents/{purpose}` | 200, 422 | Bearer JWT |
| 8 | `GET` | `/api/v1/users/me/outbound` | 200 | Bearer JWT |
| 9 | `GET` | `/api/v1/users` | 200, 422 | Bearer JWT |
| 10 | `GET` | `/api/v1/demo/homes` | 200 | công khai |
| 11 | `POST` | `/api/v1/demo/homes/{key}/view` | 200, 422 | Bearer JWT |
| 12 | `POST` | `/api/v1/demo/homes/{key}/guest` | 200, 422 | công khai |
| 13 | `GET` | `/api/v1/homes/current` | 200 | Bearer JWT |
| 14 | `PATCH` | `/api/v1/homes/current` | 200, 422 | Bearer JWT |
| 15 | `GET` | `/api/v1/homes/current/privacy` | 200 | Bearer JWT |
| 16 | `DELETE` | `/api/v1/homes/current/history` | 204, 422 | Bearer JWT |
| 17 | `POST` | `/api/v1/homes/current/invites` | 201 | Bearer JWT |
| 18 | `POST` | `/api/v1/homes/invites/accept` | 200, 422 | Bearer JWT |
| 19 | `GET` | `/api/v1/homes/current/members` | 200 | Bearer JWT |
| 20 | `PATCH` | `/api/v1/homes/current/members/{user_id}` | 204, 422 | Bearer JWT |
| 21 | `DELETE` | `/api/v1/homes/current/members/{user_id}` | 204, 422 | Bearer JWT |
| 22 | `DELETE` | `/api/v1/homes/current/membership` | 204 | Bearer JWT |
| 23 | `GET` | `/api/v1/homes/provinces` | 200 | công khai |
| 24 | `GET` | `/api/v1/energy/overview` | 200 | Bearer JWT |
| 25 | `GET` | `/api/v1/energy/series` | 200, 422 | Bearer JWT |
| 26 | `GET` | `/api/v1/energy/stream` | 200 | Bearer JWT |
| 27 | `GET` | `/api/v1/energy/devices` | 200 | Bearer JWT |
| 28 | `GET` | `/api/v1/energy/devices/{device_id}` | 200, 422 | Bearer JWT |
| 29 | `GET` | `/api/v1/energy/activity` | 200 | Bearer JWT |
| 30 | `GET` | `/api/v1/energy/weather` | 200, 422 | Bearer JWT |
| 31 | `GET` | `/api/v1/expected` | 200, 422 | Bearer JWT |
| 32 | `GET` | `/api/v1/billing/current` | 200 | Bearer JWT |
| 33 | `GET` | `/api/v1/billing/history` | 200 | Bearer JWT |
| 34 | `GET` | `/api/v1/billing/forecast` | 200 | Bearer JWT |
| 35 | `GET` | `/api/v1/billing/devices/forecast` | 200 | Bearer JWT |
| 36 | `GET` | `/api/v1/insights/alerts` | 200, 422 | Bearer JWT |
| 37 | `PATCH` | `/api/v1/insights/alerts/{alert_id}` | 204, 422 | Bearer JWT |
| 38 | `POST` | `/api/v1/insights/alerts/{alert_id}/feedback` | 204, 422 | Bearer JWT |
| 39 | `GET` | `/api/v1/insights/cohort` | 200 | Bearer JWT |
| 40 | `POST` | `/api/v1/insights/plans` | 201, 422 | Bearer JWT |
| 41 | `GET` | `/api/v1/insights/plans/basis` | 200 | Bearer JWT |
| 42 | `GET` | `/api/v1/insights/plans/history` | 200 | Bearer JWT |
| 43 | `GET` | `/api/v1/insights/plans/current` | 200 | Bearer JWT |
| 44 | `DELETE` | `/api/v1/insights/plans/current` | 204 | Bearer JWT |
| 45 | `GET` | `/api/v1/insights/plans/{plan_id}` | 200, 422 | Bearer JWT |
| 46 | `GET` | `/api/v1/insights/watches` | 200 | Bearer JWT |
| 47 | `POST` | `/api/v1/insights/watches` | 201, 422 | Bearer JWT |
| 48 | `DELETE` | `/api/v1/insights/watches/{watch_id}` | 204, 422 | Bearer JWT |
| 49 | `POST` | `/api/v1/copilot/chat` | 200, 422 | Bearer JWT |
| 50 | `GET` | `/api/v1/copilot/conversations` | 200 | Bearer JWT |
| 51 | `DELETE` | `/api/v1/copilot/conversations` | 204 | Bearer JWT |
| 52 | `GET` | `/api/v1/copilot/conversations/{conversation_id}` | 200, 422 | Bearer JWT |
| 53 | `PATCH` | `/api/v1/copilot/conversations/{conversation_id}` | 200, 422 | Bearer JWT |
| 54 | `DELETE` | `/api/v1/copilot/conversations/{conversation_id}` | 204, 422 | Bearer JWT |
| 55 | `PUT` | `/api/v1/copilot/messages/{message_id}/feedback` | 204, 422 | Bearer JWT |
| 56 | `POST` | `/api/v1/copilot/voice/transcribe` | 200, 422 | Bearer JWT |
| 57 | `GET` | `/api/v1/copilot/messages/{message_id}/speech` | 200, 422 | Bearer JWT |

Các route không khai `401`, `403`, `404`, `409`, `429`, `503` trong OpenAPI dù mã có trả (mục 3.9).

## C. Các service trong compose

### C.1 Compose project wattprint (`docker-compose.yml`)

| Service | Tên container | Ảnh | Cổng | Khởi động lại | Dòng |
|---|---|---|---|---|---|
| db | wattprint-db | `timescale/timescaledb:2.31.0-pg18` | 127.0.0.1:11096 | unless-stopped | 17 |
| keycloak-db | wattprint-keycloak-db | `postgres:18-alpine` | không mở (nội bộ 11097) | unless-stopped | 46 |
| keycloak | wattprint-keycloak | `quay.io/keycloak/keycloak:26.2` | 127.0.0.1:11095 | unless-stopped | 63 |
| mailpit | wattprint-mailpit | `axllent/mailpit:v1.27.4` | 127.0.0.1:11099 | unless-stopped | 113 |
| api | wattprint-api | xây từ `Dockerfile` | 127.0.0.1:11093 | unless-stopped | 121 |
| replay | wattprint-replay | xây từ `Dockerfile` | không mở | unless-stopped | 161 |
| insight | wattprint-insight | xây từ `Dockerfile` | không mở | unless-stopped | 179 |
| nilm | wattprint-nilm | `wattprint-nilm` (`Dockerfile` với `WITH_NILM=1`) | không mở | unless-stopped | 203 |

### C.2 Compose project của agent Text2SQL (container đang chạy)

| Container | Ảnh | Cổng |
|---|---|---|
| ai-agent-superset-standalone-backend-1 | xây từ `wattprint-agent/backend/Dockerfile` | 127.0.0.1:11101 và 127.0.0.1:11104 |
| ai-agent-superset-standalone-frontend-1 | xây từ `wattprint-agent/frontend/Dockerfile` | 127.0.0.1:11100 |
| ai-agent-superset-standalone-ingestion-worker-1 | cùng ảnh backend | không mở |
| ai-agent-superset-standalone-postgres-1 | `postgres:17-alpine` | 127.0.0.1:11102 |
| ai-agent-superset-standalone-qdrant-1 | `qdrant/qdrant:v1.20.1` | 127.0.0.1:11103 |

Nguồn: `docker ps` ngày 02/12/2026 và `wattprint-agent/compose.yaml`. Tên project `ai-agent-superset-standalone` là tên thư mục compose của agent, giữ nguyên.

## D. Biến môi trường chính của api

| Biến | Ý nghĩa | Mặc định trong `app/config.py` |
|---|---|---|
| `DATABASE_URL` | Kết nối database | `postgresql+asyncpg://...:11096/wattprint` |
| `KEYCLOAK_ISSUER` | Giá trị `iss` của token | `http://localhost:11095/realms/wattprint` |
| `KEYCLOAK_JWKS_URL` | Nơi api lấy khóa. Rỗng: suy ra từ issuer | rỗng |
| `KEYCLOAK_AUDIENCE` | Đối tượng của token | `wattprint-api` |
| `KEYCLOAK_CLIENT_IDS` | Client được chấp nhận (`azp`) | `wattprint-mobile,wattprint-web` |
| `WATTPRINT_WEB_CLIENT_SECRET`, `DEMO_ADMIN_CLIENT_SECRET` | Tạo khách demo. Một trong hai rỗng thì 503 | rỗng |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | LLM của Wappi. Khóa rỗng thì 503 | rỗng, `openai/gpt-6-luna` |
| `COPILOT_LLM_TIMEOUT_S`, `COPILOT_LLM_COOLDOWN_S` | Timeout 20 giây, nghỉ 60 giây | 20.0, 60.0 |
| `TEXT2SQL_URL`, `TEXT2SQL_CONNECTION_ID`, `TEXT2SQL_SERVICE_KEY` | Địa chỉ, kết nối đã đăng ký và khóa dịch vụ của Text2SQL | `http://host.docker.internal:11101`, rỗng, rỗng |
| `OPENWEATHER_API_KEY` | Thời tiết. Rỗng thì `/energy/weather` trả 503 | rỗng |
| `CONSENT_ENFORCED`, `RETENTION_TIERS` | Bắt buộc đồng ý, xóa dữ liệu theo bậc | `false`, `false` |
| `NILM_POLL_S`, `INSIGHT_POLL_S` | Chu kỳ poll của hai worker | 60, 60 |

## E. Nguồn của các số liệu trong báo cáo

| Số liệu | Cách kiểm ngày 02/12/2026 |
|---|---|
| 57 route của api (48 đường dẫn), 72 schema | `curl -s localhost:11093/openapi.json`, đếm phương thức trong `paths` |
| 97 route của agent (71 đường dẫn), 118 schema | `curl -s localhost:11101/openapi.json`, đếm phương thức trong `paths` |
| 8 service compose backend | `docker compose config --services` |
| 13 container đang chạy | `docker ps` |
| 54 bảng, 3 hypertable, 6 continuous aggregate, head `b7d3e1a9c625` | `psql` trong container `wattprint-db` (`pg_tables`, `timescaledb_information`, `alembic_version`) |
| 1073 ca pytest được thu thập (đếm ngày 02/12/2026) | `pytest --collect-only` trong container `wattprint-api` |
| 17 công cụ Wappi | `len(TOOLS)` trong container `wattprint-api` |
| 43 mã lỗi | Duyệt lớp con của `AppError` trong container `wattprint-api` |
| 3 nhà demo | `GET /api/v1/demo/homes` |
| Timeout, hạn mức, đường dẫn tệp và dòng | Đọc mã nguồn ngày 02/12/2026 |
| 374 ca pytest của agent, 56 tệp vitest và 2 spec Playwright của web, nhận xét bảo mật về agent | Từ audit ngày 02/12/2026 (`docs/work/2026-12-02-docs-rebuild/audit/`), chưa kiểm lại |
