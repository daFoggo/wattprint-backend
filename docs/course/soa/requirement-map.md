# Bản đồ yêu cầu SOA

Đối chiếu đề bài lớn môn SOA (bản gốc không giữ trong repo) với code ngày 2026-12-04. Hệ thống: bốn service trong repo này (account, energy = `services/core`, copilot, notification) và text2sql ở repo `wattprint-agent`. Kiến trúc: [report/08](report/08-kien-truc-muc-tieu.md), thiết kế và lộ trình: [target.md](../../architecture/target.md).

Trạng thái: **Có** (đủ theo chữ của đề), **Một phần**, **Chưa**.

Viết tắt đường dẫn: `A` = `services/account/account_service`, `C` = `services/copilot/copilot_service`, `N` = `services/notification/notification_service`, `E` = `services/core/app`, `L` = `libs/wattprint_common/wattprint_common`.

## Yêu cầu bắt buộc

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| M1 | Bài toán, người dùng, ≥5 quy tắc nghiệp vụ | 9 quy tắc có mã lỗi riêng (bảng dưới) | Có | bảng dưới |
| M2 | ≥3 service nghiệp vụ, mã và dữ liệu riêng, giải thích cách chia | account, energy, copilot, notification: mỗi service một thư mục, một Dockerfile, một database. Text2sql là service thứ năm, repo và database riêng. Kiểm sở hữu: 0 khóa ngoại, 0 SQL, 0 import chéo. Còn lại: chung thư viện `L`; bản cũ của bảng account, copilot chưa xóa khỏi database energy; mỗi service chạy bằng role `*_app` chỉ đọc ghi dòng, migration chạy bằng role chủ sở hữu (`libs/wattprint_common/wattprint_common/db_roles.py`) | Có | `docker-compose.yml` (service `account`, `api`, `copilot`, `notification`, `*-db`), `services/core/scripts/check_ownership.py`, [debt.md](../../debt.md), [target.md](../../architecture/target.md) mục 1, 3 |
| M3 | Mỗi service ≥4 endpoint REST, ≥1 endpoint trả 4xx theo nghiệp vụ, một tệp OpenAPI | Không kể `/health`: account 15, energy 30, copilot 9 (2 route giọng nói đang trả 503), notification 4. Bốn tệp OpenAPI khai 4xx với thân `ErrorBody`. Tệp OpenAPI của text2sql chỉ khai 200, 201, 204, 422 | Một phần (thiếu ở text2sql) | `api/openapi-{account,energy,copilot,notification}.json`, `api/openapi-wattprint-agent.json`, `services/core/scripts/export_openapi.py` |
| M4 | Gateway là điểm vào duy nhất, chỉ định tuyến và áp chính sách | Envoy là cổng duy nhất của bốn service (các service chỉ `expose`). `/api/v1/internal` trả 404. Text2sql chỉ được copilot và energy gọi, nhưng compose của agent có cổng riêng 11101 | Có | `docker-compose.yml:392-397` (service `envoy`, mục `ports`), `envoy/envoy.yaml:149` |
| M5 | Timeout và thử lại cho mọi lời gọi; phân biệt 4xx và 503/504; địa chỉ từ biến môi trường; `GET /health` | Bảng "Độ tin cậy". Lời gọi giữa service qua `ServiceClient`: 4xx giữ nguyên, 503, 504. Bốn service có `/api/v1/health` (có `SELECT 1`); chỉ health của energy đi ra qua gateway. Giới hạn: lỗi text2sql và LLM khi luồng đã mở không thành 503/504; địa chỉ upstream của Envoy viết cứng trong `envoy.yaml` | Có | `L/http.py:31`, `L/exceptions.py:106`, `E/routers/health.py` |
| M6 | Luồng qua ≥2 service có hoàn tác hoặc trạng thái chờ | Saga xóa tài khoản: account, energy, copilot, notification, Keycloak; energy từ chối thì `COMPENSATED`, bên khác lỗi thì chờ và quét lại, trả 202. Khách demo: lỗi giữa chừng thì xóa ngược, không xóa được thì `ORPHAN` | Có | `A/services/account.py:35,49,103,132,196`, `A/services/demo.py:231,254,305` |
| M7 | Dockerfile mỗi service, `docker compose up` chạy cả hệ thống | Bốn Dockerfile, một lệnh cho backend WattPrint. Text2sql chạy bằng compose thứ hai, nối vào mạng `wattprint_default`; dashboard chạy ngoài compose | Một phần | `services/*/Dockerfile`, `docker-compose.yml`, `wattprint-agent:compose.wattprint.yaml` |
| M8 | Postman ≥10 request có lỗi nghiệp vụ; ≥2 tình huống lỗi có số liệu trước và sau | Bốn bộ: 15, 16, 16, 13 request; lần chạy gần nhất 88 assertion, 0 lỗi. Đo sau khi tách: tắt account, copilot-db, db của energy, api, RabbitMQ, notification, SMTP, energy (với text2sql), Keycloak treo; "trước" lấy từ K1-K6 | Có | `api/postman/`, `api/newman-run.txt`, `api/fault-results.md` |

## Điểm cộng

| # | Đề bài đòi | Hiện trạng | Trạng thái | Bằng chứng |
|---|---|---|---|---|
| B1 | RabbitMQ, consumer idempotent, DLQ (+0,5) | Outbox ở bên phát, inbox `tb_processed_message`, queue quorum giao tối đa 5 lần rồi vào `<queue>.dlq`, có script phát lại | Có | `L/events.py:39,90,178,201`, `services/core/scripts/replay_dlq.py` |
| B2 | JWT kiểm ở gateway (+0,25) | `jwt_authn` (chữ ký, `iss`, `aud`), sau đó `ext_authz` gọi account | Có | `envoy/envoy.yaml:50,71` |
| B3 | Circuit breaker hoặc bulkhead (+0,25) | Cả hai trong `ServiceClient` (mỗi đích một breaker và một semaphore); Envoy giới hạn số yêu cầu mỗi cluster. Lời gọi tới LLM, text2sql, Keycloak không qua `ServiceClient` | Có | `L/http.py:62,99`, `envoy/envoy.yaml:200` |
| B4 | CI chạy test hoặc log tập trung (+0,25) | CI chạy lint, kiểm ranh giới và pytest. Lần chạy `main` gần nhất kiểm ngày 03/12 (run 47040769371) **đỏ**: 3 test contract; bản sửa chưa được CI chạy. Newman không nằm trong CI. Không có log tập trung | Có (hẹp) | `.github/workflows/ci.yml:9,23,63`, [debt.md](../../debt.md) |

## Quy tắc nghiệp vụ (M1)

| Quy tắc | Từ chối | Nguồn |
|---|---|---|
| Mỗi người một nhà (`uq_home_member_user_id`) | 409 `already_has_home` | `services/account/alembic/versions/20261203_7c4e2a91b6d3_initial.py:34`, `A/services/members.py:112` |
| Người xem không ghi vào trạng thái chung của nhà | 403 `home_read_only` | `E/modules/home/dependencies.py:50` |
| Thành viên mức `daily` không xem số mịn hơn ngày | 403 `detail_restricted` | `E/modules/home/dependencies.py:60` |
| Chỉ chủ nhà mời, sửa nhà, xóa lịch sử; nhà demo không nhận thành viên, không xóa lịch sử | 403 `home_owner_required`, 403 `demo_home_read_only` | `A/services/members.py:43,49`, `E/modules/home/services/home.py:88-90` |
| Mã mời sống 7 ngày, thử tối đa 10 lần trong 15 phút; khách demo không vào nhà | 404 `invite_invalid`, 429 `invite_rate_limited`, 403 `guest_cannot_join` | `A/services/members.py:31-32,60,67,98` |
| Chủ nhà còn thành viên khác thì không xóa được tài khoản | 409 `home_has_members` | `A/services/account.py:49` |
| Khách demo sống 24 giờ, tối đa 500 cùng lúc, 20 mỗi phút, 5 mỗi người truy cập | 503 `demo_full`, 429 `demo_rate_limited`, 403 `demo_forbidden` | `A/services/demo.py:47-50,57,305` |
| Tài khoản đã là thành viên không chuyển sang xem nhà demo | 409 `demo_not_for_members` | `A/services/demo.py:132` |
| Phải đồng ý trước khi gửi dữ liệu ra AI (khi bật `CONSENT_ENFORCED`, mặc định tắt) | 403 `consent_required` | `L/outbound.py:83`, `C/routes/copilot.py:58` |

Thêm: 429 `copilot_rate_limited`, 20 câu mỗi phút (`C/services/conversations.py:45`).

## Độ tin cậy (M5)

| Lời gọi | Timeout | Thử lại | Khi lỗi | Nguồn |
|---|---|---|---|---|
| Envoy tới account (`ext_authz`) | 2 s | Không | 503 | `envoy/envoy.yaml:71-79` |
| Envoy tới service | 2-30 s theo route; SSE chỉ có idle 150 s, 300 s | Một lần, chỉ một số route GET, lỗi kết nối | 503, 504 | `envoy/envoy.yaml:99` |
| Service tới service (mặc định) | nối 0,5 s, tổng 2 s | 2 lần cho GET hoặc có `Idempotency-Key` (account tới notification: 1) | 503 `<tên>_unavailable`, 504 `<tên>_timeout`; breaker mở 30 s sau 5 lỗi | `L/http.py:31-135`, `A/services/clients.py` |
| Core hỏi account mức chi tiết, chủ nhà | như trên, nhớ 30 s | như trên | đóng: `daily`, không ai là chủ | `E/common/membership.py:30-48` |
| Copilot tới công cụ của energy | nối 1 s, tổng 30 s; ghi 130 s | 1 lần, chỉ lời ghi có khóa | công cụ báo lỗi, chat vẫn trả lời | `C/services/tool_client.py:29-35` |
| LLM (OpenRouter) | 20 s, nối 5 s | Không lặp; chuyển provider nếu chưa có chữ | 503 `copilot_unavailable`; luồng đã mở thì 200 và sự kiện `error` | `C/services/llm.py:101,146` |
| Bộ lọc an toàn | 10 s, nối 5 s | Không | câu hỏi đi qua | `C/services/guard.py:45` |
| Text2sql (copilot, energy) | 120 s | Không | công cụ báo lỗi, không map 503/504 | `C/services/tools.py:163-186`, `E/modules/tools/services/tools.py:761` |
| OpenWeather | 5 s | Không | 503 `weather_unavailable` | `E/modules/energy/services/weather.py:102` |
| Keycloak (JWKS ở account) | 5 s | Không | 503 `identity_provider_unavailable` | `A/services/token.py:9` |
| Keycloak (khách demo, saga) | 10 s | Quét lại với backoff 1 phút đến 1 giờ | 503 `demo_unavailable`; saga chờ, 202 | `A/services/demo.py:318`, `A/services/account.py:132` |
| SMTP | 20 s | Sau 1, 5, 30 phút, tối đa 5 lần | `DEAD` | `N/services/sender.py:32-33,48` |
| Telegram | 5 s | cùng hàng gửi với thư | như trên | `N/services/sender.py:64` |
| Database mất | | | 503 `database_unavailable`, có `Retry-After` | `L/exceptions.py:106-120` |

Thân lỗi của service: `{"detail", "code"}`. Lỗi do gateway tự sinh (401, 429, 503) lại là `{"code", "message"}` (`envoy/envoy.yaml:20-33`).

## Kiểm lại

| Việc | Lệnh |
|---|---|
| Xuất lại OpenAPI | `uv run python services/core/scripts/export_openapi.py` |
| Sở hữu dữ liệu, ranh giới | `uv run python services/core/scripts/check_ownership.py`, `check_boundaries.py` cùng thư mục |
| Postman | [api/postman/README.md](api/postman/README.md) |
| Đo lỗi | `api/fault_m7.sh <kịch bản>` |
| CI | `gh run list -R daFoggo/wattprint-backend` |
