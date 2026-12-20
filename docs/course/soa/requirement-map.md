# Bản đồ yêu cầu SOA

Bảng đối chiếu yêu cầu SOA với năm service của WattPrint. [Kiến trúc](../../system/architecture/README.md).

Trạng thái: **Có** (đủ theo chữ của đề), **Một phần**, **Chưa**.

Viết tắt đường dẫn: `A` = `services/account/account_service`, `C` = `services/copilot/copilot_service`, `N` = `services/notification/notification_service`, `E` = `services/core/app`, `L` = `libs/wattprint_common/wattprint_common`.

## Yêu cầu bắt buộc

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| M1 | Bài toán, người dùng, ≥5 quy tắc nghiệp vụ | 15 quy tắc có mã lỗi riêng (báo cáo, Bảng 1.2; bảng dưới là các quy tắc chính) | Có | bảng dưới |
| Ứng dụng khách | Web và Android | Dashboard Next.js gọi Envoy từ máy chủ. Android Expo gọi cùng cổng, đăng nhập Keycloak PKCE hoặc dùng khách demo. Cả hai áp dụng cùng vai trò và quyền theo hộ. Android nhận FCM và xem trạng thái đọc. | Có | [Kiến trúc](../../system/architecture/README.md) |
| M2 | ≥3 service nghiệp vụ, mã và dữ liệu riêng, giải thích cách chia | account, energy, copilot, notification: mỗi service một thư mục, một Dockerfile, một database. Text2sql là service thứ năm, thư mục, Dockerfile và database riêng. Kiểm sở hữu: 0 khóa ngoại, 0 SQL, 0 import chéo. Còn lại: chung thư viện `L` và một `uv.lock`; bản cũ của bảng account, copilot đã xóa khỏi database energy (revision `c5e9a2d7f1b8`, `a8d3f6b1c4e7`); mỗi service chạy bằng role `*_app` chỉ đọc ghi dòng, migration chạy bằng role chủ sở hữu (`libs/wattprint_common/wattprint_common/db_roles.py`) | Có | `docker-compose.yml` (service `account`, `api`, `copilot`, `notification`, `*-db`), `services/core/scripts/check_ownership.py`, [debt.md](../../debt.md), [target.md](../../system/architecture/target.md) mục 1, 3 |
| M3 | Mỗi service ≥4 endpoint REST, ≥1 endpoint trả 4xx theo nghiệp vụ, một tệp OpenAPI | Không kể `/health`: account 31, energy 31, copilot 15, notification 8. Envoy chuyển 85 thao tác đến bốn service này. Text2sql có 63 thao tác nội bộ. Cả năm tệp OpenAPI khai 4xx với thân `ErrorBody` (text2sql: 401, 422, 503 trên mọi route, `main.py:42-45`); 503/504 chỉ khai ở route thật sự gọi service khác (`upstream()`, `L/exceptions.py:97`) | Có | `api/openapi-{account,energy,copilot,notification}.json`, `api/openapi-text2sql.json`, `services/core/scripts/export_openapi.py` |
| M4 | Gateway là điểm vào duy nhất, chỉ định tuyến và áp chính sách | Envoy là cổng duy nhất của bốn service (các service chỉ `expose`). `/api/v1/internal` trả 404. Text2sql chỉ được copilot và energy gọi, cổng quản trị 21101 của text2sql chỉ mở trên loopback máy chủ | Có | `docker-compose.yml:529` (service `envoy`, mục `ports`), `envoy/envoy.yaml:160,169` (404 cho `/docs` và `/internal`) |
| M5 | Timeout và thử lại cho mọi lời gọi; phân biệt 4xx và 503/504; địa chỉ từ biến môi trường; `GET /health` | Bảng "Độ tin cậy". Lời gọi giữa service qua `ServiceClient`: 4xx giữ nguyên, 503, 504. Bốn service có `/api/v1/health` (có `SELECT 1`); chỉ health của energy đi ra qua gateway. Giới hạn: lỗi text2sql và LLM khi luồng đã mở không thành 503/504; địa chỉ upstream của Envoy viết cứng trong `envoy.yaml` | Có | `L/http.py:30`, `L/exceptions.py:97,106`, `E/routers/health.py` |
| M6 | Luồng qua ≥2 service có hoàn tác hoặc trạng thái chờ | Saga xóa tài khoản bắt đầu sau step-up. `account` gọi `energy`, `copilot`, `notification` và Keycloak; energy từ chối thì `COMPENSATED`, bên khác lỗi thì chờ và quét lại, trả 202. Khách demo: lỗi giữa chừng thì xóa ngược, không xóa được thì `ORPHAN` | Có | `A/services/account.py:35,49,103,132,196`, `A/services/demo.py:231,254,305` |
| M7 | Dockerfile mỗi service, `docker compose up` chạy cả hệ thống | Năm Dockerfile. Compose khai 22 dịch vụ gồm các container khởi tạo dữ liệu. Production dùng `docker-compose.prod.yml`. Dashboard và Android dùng API production ngoài Compose. | Có | `services/*/Dockerfile`, `docker-compose.yml`, `docker-compose.prod.yml`, `scripts/smoke_up.sh` |
| M8 | Postman ≥10 request có lỗi nghiệp vụ; ≥2 tình huống lỗi có số liệu trước và sau | Bốn bộ: account 16, energy 17, copilot 17, notification 14 request (đếm từ `api/postman/*.json`); 64 yêu cầu, 96 kiểm tra, 0 lỗi (18/12/2026). Đo sau khi tách: tắt account, copilot-db, db của energy, api, RabbitMQ, notification, SMTP, energy (với text2sql), Keycloak treo; "trước" lấy từ K1-K6 | Có | `api/postman/`, `api/newman-run.txt`, `api/fault-results.md` |

## Điểm cộng

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| B1 | RabbitMQ, consumer idempotent, DLQ (+0,5) | Outbox ở bên phát, inbox `tb_processed_message`, queue quorum giao 6 lần (`x-delivery-limit` 5 lần giao lại) rồi vào `<queue>.dlq`, có script phát lại và script minh họa | Có | `L/events.py:29,40,91,179,229`, `services/core/scripts/replay_dlq.py`, `services/core/scripts/demo_dlq.py` |
| B2 | JWT kiểm ở gateway (+0,25) | `jwt_authn` (chữ ký, `iss`, `aud`), sau đó `ext_authz` gọi account (fail-closed: `failure_mode_allow: false`) | Có | `envoy/envoy.yaml:58-61,82-90` |
| B3 | Circuit breaker hoặc bulkhead (+0,25) | Cả hai trong `ServiceClient` (mỗi đích một breaker và một semaphore); Envoy giới hạn số yêu cầu mỗi cluster. Breaker mở sau 5 lần thử hỏng liên tiếp (không phải 5 lời gọi). Lời gọi tới LLM, Keycloak và luồng copilot → text2sql không qua `ServiceClient` | Có | `L/http.py:61-77,98-107`, `envoy/envoy.yaml:236` |
| B4 | CI chạy test hoặc log tập trung (+0,25) | GitHub Actions chạy lint, kiểm ranh giới, kiểm sở hữu và pytest. | Có | `.github/workflows/ci.yml` |

## Quy tắc nghiệp vụ (M1)

| Quy tắc | Từ chối | Nguồn |
|---|---|---|
| Mỗi người một nhà (`uq_home_member_user_id`) | 409 `already_has_home` | `services/account/alembic/versions/20261203_7c4e2a91b6d3_initial.py:34`, `A/services/members.py:112` |
| Người xem không ghi vào trạng thái chung của nhà | 403 `home_read_only` | `E/modules/home/dependencies.py:50` |
| Thành viên mức `daily` không xem số mịn hơn ngày | 403 `detail_restricted` | `E/modules/home/dependencies.py:60` |
| Chỉ chủ nhà mời, sửa nhà, xóa lịch sử; nhà demo không nhận thành viên, không xóa lịch sử | 403 `home_owner_required`, 403 `demo_home_read_only` | `A/services/members.py:43,49`, `E/modules/home/services/home.py:88-90` |
| Mã mời sống 7 ngày, thử tối đa 10 lần trong 15 phút; khách demo không vào nhà | 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `guest_cannot_join` | `A/services/members.py:31-32,60,67,98` |
| Chủ nhà còn thành viên khác thì không xóa được tài khoản | 409 `home_has_members` | `A/services/account.py:49` |
| Khách demo sống 24 giờ, tối đa 500 cùng lúc, 20 mỗi phút, 5 mỗi người truy cập | 503 `demo_full`, 429 `demo_rate_limited`, 403 `demo_forbidden` | `A/services/demo.py:48-53,57,305` |
| Tài khoản đã là thành viên không chuyển sang xem nhà demo | 409 `demo_not_for_members` | `A/services/demo.py:132` |
| Phải đồng ý trước khi gửi dữ liệu ra AI (khi bật `CONSENT_ENFORCED`: mặc định trong code tắt, `core/app/config.py:90`; compose demo bật) | 403 `consent_required` | `L/outbound.py:83`, `C/routes/copilot.py:58` |

Thêm: 429 `copilot_rate_limited`, 20 câu mỗi phút (`C/services/conversations.py:16,46`).

## Độ tin cậy (M5)

| Lời gọi | Timeout | Thử lại | Khi lỗi | Nguồn |
|---|---|---|---|---|
| Envoy tới account (`ext_authz`) | 2 s | Không | 503 | `envoy/envoy.yaml:82-90` |
| Envoy tới service | 2 đến 120 s theo route; SSE chỉ có idle 60 s, 150 s, 300 s | Một lần, chỉ một số route GET, `connect-failure,refused-stream,reset` | 503, 504 | `envoy/envoy.yaml:124-222` (timeout), `:178,186,195,224` (retry) |
| Service tới service (mặc định) | nối 0,5 s, tổng 2 s | 2 lần cho GET hoặc có `Idempotency-Key` (account tới notification: 1) | 503 `<tên>_unavailable`, 504 `<tên>_timeout`; breaker mở 30 s sau 5 lần thử hỏng | `L/http.py:30-133`, `A/services/clients.py` |
| Core hỏi account mức chi tiết, chủ nhà | như trên, nhớ 30 s | như trên | đóng: `daily`, không ai là chủ | `E/common/membership.py:30-48` |
| Copilot tới công cụ của energy | nối 1 s, tổng 30 s; ghi 130 s | Không thử lại (`retries=0`) | công cụ báo lỗi, chat vẫn trả lời | `C/services/tool_client.py:28-39` |
| Copilot tới account và notification | nối 1 s, tổng 10 s | 2 lần cho GET hoặc có `Idempotency-Key` | 503, 504 hoặc báo lỗi hành động | `C/services/tool_client.py:42-65` |
| LLM (OpenRouter) | 20 s, nối 5 s | Không lặp; chuyển provider nếu chưa có chữ | 503 `copilot_unavailable`; luồng đã mở thì 200 và sự kiện `error` | `C/services/llm.py:101,146` |
| Bộ lọc an toàn | 10 s, nối 5 s | Không | câu hỏi đi qua | `C/services/guard.py:45` |
| Text2sql (copilot, energy) | 120 s | Không | copilot: luồng httpx, công cụ báo lỗi, không map 503/504; energy: `ServiceClient` (`retries=0`), 503/504 → công cụ từ chối | `C/services/tools.py:186`, `E/modules/tools/services/tools.py:925-945,785-787` |
| Text2sql tới energy (kéo bản đọc) | nối 1 s, tổng 30 s | Không; kéo lại lượt sau | giữ bản đã có | `services/text2sql/text2sql_service/modules/text2sql/services/analytics_sync.py:141-148` |
| OpenWeather | 5 s | Không | 503 `weather_unavailable` | `E/modules/energy/services/weather.py:102` |
| Keycloak (JWKS ở account) | 5 s | Không | 503 `identity_provider_unavailable` | `A/services/token.py:9` |
| Keycloak (khách demo, saga) | 10 s | Quét lại với backoff 1 phút đến 1 giờ | 503 `demo_unavailable`; saga chờ, 202 | `A/services/demo.py:318`, `A/services/account.py:132` |
| SMTP | 20 s | Sau 1, 5, 30 phút, tối đa 5 lần | `DEAD` | `N/services/sender.py:32-33,48` |
| Telegram | 5 s | cùng hàng gửi với thư | như trên | `N/services/sender.py:64` |
| Database mất | | | 503 `database_unavailable`, có `Retry-After` | `L/exceptions.py:106-120` |

Thân lỗi của service: `{"detail", "code"}`. Lỗi do gateway tự sinh (401, 429, 503, 504) dùng cùng dạng `{"code", "detail"}` (`envoy/envoy.yaml:21-35`).

## Kiểm lại

| Việc | Lệnh |
|---|---|
| Xuất lại OpenAPI | `uv run python services/core/scripts/export_openapi.py` |
| Sở hữu dữ liệu, ranh giới | `uv run python services/core/scripts/check_ownership.py`, `check_boundaries.py` cùng thư mục |
| Postman | [api/postman/README.md](api/postman/README.md) |
| Đo lỗi | `api/fault_m7.sh <kịch bản>` |
| CI | `gh run list -R daFoggo/wattprint-backend` |
