# Audit yêu cầu SOA — wattprint-fastapi (2026-12-09)

Chỉ đọc. Nguồn: `docs/course/soa/de-bai-soa.pdf`, code tại commit `7b40f2f`, stack `btl-wattprint` đang chạy (chỉ `docker compose ps`, `GET /health` trong từng container, `curl` gateway; không stop/pause). Đường dẫn tương đối từ `D:\Dev_Projects\project-wattprint\wattprint-fastapi`.

Viết tắt: `A`=`services/account/account_service`, `C`=`services/copilot/copilot_service`, `N`=`services/notification/notification_service`, `E`=`services/core/app`, `T`=`services/text2sql/text2sql_service`, `L`=`libs/wattprint_common/wattprint_common`.

Nhóm 3 người (`docs/course/phan-cong.md`) → đề đòi tối thiểu **3** service nghiệp vụ. Repo có 5.

## 1. Kết luận nhanh

| # | Yêu cầu | Kết luận | Chỗ thiếu chính |
|---|---|---|---|
| M1 | Nghiệp vụ, ≥5 quy tắc | **Triệt để** | 1 quy tắc (`consent_required`) mặc định TẮT (`CONSENT_ENFORCED=false`, stack đang chạy cũng false) |
| M2 | Phân rã, mã + dữ liệu riêng | **Triệt để** (có nợ phải giải thích) | Bảng cũ của account/copilot còn trong DB energy (`docs/debt.md:16`); lib chung `L` |
| M3 | ≥4 REST/service, 4xx nghiệp vụ, OpenAPI | **Lẻ tẻ** | OpenAPI text2sql không khai 4xx nào; OpenAPI account lệch code 3 route; không file nào khai 503/504 |
| M4 | Gateway chỉ định tuyến | **Triệt để** | Nhiều cổng loopback khác (DB, text2sql, Keycloak, RabbitMQ UI) cần giải thích; upstream viết cứng trong `envoy.yaml` |
| M5 | Timeout/retry/4xx vs 503/504/env/health ở MỌI lời gọi | **Lẻ tẻ** | 2 lời gọi liên service tới text2sql không qua `ServiceClient` (không breaker, không retry, lỗi không thành 503/504); Keycloak gọi bằng httpx trần |
| M6 | Luồng ≥2 service, hoàn tác/PENDING | **Triệt để** | Nhánh `COMPENSATED` gần như không thể xảy ra; hoàn tác thật nằm ở luồng khách demo |
| M7 | Dockerfile + `docker compose up` một lệnh | **Lẻ tẻ** (trên máy nhóm: có) | Clone mới không chạy một lệnh: `.env` ~20 biến bắt buộc, CSV REFIT + jar theme bị gitignore, seed chạy trên host, `analytics_setup` text2sql thủ công |
| M8 | Postman ≥10 + ≥2 lỗi có số trước/sau | **Lẻ tẻ** (đủ chữ, bằng chứng cũ) | Postman cần `CONSENT_ENFORCED=true` (stack đang false); `newman-run.txt` chạy cổng cũ 11093; "trước" lấy từ bản monolith 02/12; `fault_m7.sh:90` sai tên container |
| B1 | RabbitMQ idempotent + DLQ | **Triệt để** | DLQ chỉ chứng minh bằng test, chưa có kịch bản demo |
| B2 | JWT ở gateway | **Triệt để** | — |
| B3 | Circuit breaker / bulkhead | **Triệt để** (trừ text2sql) | Lời gọi text2sql/LLM/Keycloak không có breaker |
| B4 | CI test hoặc log tập trung | **Có** | CI 3 job, run 48159588027 (08/12) xanh; newman không trong CI; không log tập trung |

## 2. Chi tiết từng mục

### M1. Nghiệp vụ, ≥5 quy tắc — Triệt để

Đã kiểm từng quy tắc trong code (9 quy tắc + rate limit copilot):

| Quy tắc | Mã | Nơi raise (đã kiểm) |
|---|---|---|
| Mỗi người một nhà | 409 `already_has_home` | `A/services/members.py:112` |
| Người xem không ghi | 403 `home_read_only` | `E/modules/home/dependencies.py:50`, `A/services/members.py:120,179` |
| Thành viên `daily` không xem số mịn | 403 `detail_restricted` | `E/modules/home/dependencies.py:60` |
| Chỉ chủ nhà mời/xóa lịch sử; nhà demo chỉ đọc | 403 `home_owner_required`, `demo_home_read_only` | `A/services/members.py:43,49`, `E/modules/home/services/home.py:88,90` |
| Mã mời 7 ngày, 10 lần/15 phút, khách demo không vào nhà | 404/429/403 | `A/services/members.py:31-32,60,67,98` |
| Chủ nhà còn thành viên không xóa tài khoản | 409 `home_has_members` | `A/services/account.py:76` |
| Khách demo 24 h, tối đa 500 (mobile 100) | 503 `demo_full`, 429, 403 | `A/services/demo.py:48-51,315-341` |
| Đồng ý trước khi gửi AI | 403 `consent_required` | `L/outbound.py:83` — **chỉ khi `CONSENT_ENFORCED=true`** (`docker-compose.yml:27,417` mặc định false) |
| Thư thử cần đồng ý email | 409 `no_email_consent` | `N/routes/notification.py:28` |
| Wappi 20 câu/phút | 429 `copilot_rate_limited` | `C/services/conversations.py:46` |

Rủi ro nhỏ: bộ đếm thử mã mời nằm trong bộ nhớ tiến trình (`members.py:34`), reset khi restart.

### M2. Phân rã service — Triệt để (có nợ)

- 5 service, mỗi service một thư mục, một Dockerfile, một DB riêng: `account-db`, `copilot-db`, `notification-db`, `text2sql-db`, `db` (energy) — `docker-compose.yml:130-204`.
- Mỗi service chạy bằng role `*_app` riêng, migration bằng role chủ (`docker-compose.yml:317-318,359-360,398-399`).
- Không có truy cập chéo DB trong code chạy: `COPILOT_DATABASE_URL` của energy (`E/modules/insight/services/watches.py:87`) là role chỉ đọc **trên DB của energy** (`docker-compose.yml:30`), không phải DB copilot. Text2sql kéo bản đọc qua HTTP (`T/modules/text2sql/services/analytics_sync.py:137`).
- Nợ phải giải thích khi vấn đáp:
  - Bảng cũ account/copilot/`tb_user_preference`/`tb_notification_log` vẫn nằm trong DB energy và alembic core vẫn tạo (`docs/debt.md:16`). Giảng viên mở DB energy thấy bảng `tb_users` sẽ hỏi.
  - Container `api` mang `NOTIFICATION_DATABASE_URL` (chỉ cho test, `docker-compose.yml:264-265`).
  - Lib chung `L` (http, events, exceptions) — chấp nhận được nếu nói là "thư viện hạ tầng, không chứa nghiệp vụ".
- `billing`, `insight`, `expect` là module trong energy, không phải service (`phan-cong.md:11`): Trang phụ trách notification nhưng trang của Trang (insight/expect) nằm trong energy.

### M3. REST + OpenAPI — Lẻ tẻ

Đếm route thật (decorator `@router.*`, không kể tests) so với `docs/course/soa/api/openapi-*.json`:

| Service | Route công khai (+health) | Internal | OpenAPI ops | Lệch | Op có 4xx nghiệp vụ (≠422) |
|---|---|---|---|---|---|
| account | 18 + 1 | 3 + `/internal/authz` | 16 | **Thiếu 3**: `POST /demo/homes/{key}/guest/mobile`, `POST /demo/guest/refresh`, `POST /demo/guest/logout` (`A/routes/demo.py:50,87,97`, thêm 05/12; OpenAPI xuất 03/12) | 14/16 |
| energy | 30 + 1 | 8 | 31 | khớp | 29/31 |
| copilot | 9 + 1 | 2 | 10 | khớp (2 route giọng nói luôn 503 `voice_unavailable`) | 9/10 |
| notification | 4 + 1 | 2 | 5 | khớp | 4/5 |
| text2sql | 63 + 1 | — | 64 | khớp số route | **0/64**: chỉ khai 200/201/202/204/422 |

- Text2sql trong code CÓ 4xx: 401 `text2sql_claim_rejected`, 404 `text2sql_connection_not_found`, 409 `InactiveConnectionError`, `ConnectionAlreadyExistsError`... (`T/modules/text2sql/utils/exceptions.py:10-41`, `T/modules/database_connection/utils/exceptions.py:15-35`) nhưng route không khai `responses=`.
- Không file OpenAPI nào khai 503/504 (dù code trả `*_unavailable`, `database_unavailable`). Đề không bắt, nhưng mục "phân biệt 4xx với 503/504" sẽ đẹp hơn nếu OpenAPI thể hiện.
- Không có Postman cho text2sql.

### M4. API Gateway — Triệt để

- `envoy/envoy.yaml` chỉ có: rate limit toàn cổng (50-56), `jwt_authn` (57-77), `ext_authz` gọi account (78-105), bảng route + timeout + retry GET (121-210), cluster + `circuit_breakers` (211-253). **Không có luật nghiệp vụ.** Quyết định quyền nằm ở account (`/internal/authz`, `A/routes/internal.py:69`) và energy đọc header (`E/modules/home/dependencies.py`).
- `/api/v1/internal` → 404 (`envoy.yaml:160-162`); `/docs`, `/openapi.json` → 404 (`envoy.yaml:151-153`, đã kiểm live: 404).
- Điểm vấn đáp:
  - Ngoài Envoy (`:21093`) còn publish loopback: DB energy 21096, account-db 21112, copilot-db 21113, Keycloak 21095, RabbitMQ UI 21100, mailpit 21099, **text2sql 21101** (`docker-compose.yml:44,159,179,121,234,220,450`). Phải nói rõ: chỉ loopback, cho công cụ quản trị/seed; text2sql là service nội bộ, không phải API công khai.
  - Upstream (`api`, `account`, ...) viết cứng trong `envoy.yaml:217,229,237,245,253` (chỉ issuer/JWKS/key lấy từ env qua `sed`, `docker-compose.yml:512`).
  - `/api/v1/health` qua gateway chỉ tới energy (`envoy.yaml:123-124`); health của 4 service còn lại chỉ thấy qua `docker compose ps`.
  - `ext_authz` `failure_mode_allow: false` → **tắt account thì mọi route cần đăng nhập 503** (đã đo, `fault-results.md:127-136`). Là thiết kế fail-closed, nhưng là single point of failure; phải chuẩn bị câu trả lời.

### M5. Giao tiếp tin cậy — Lẻ tẻ

`ServiceClient` (`L/http.py:30-133`): timeout connect 0,5 s/total 2 s, retry 2 lần chỉ cho GET hoặc có `Idempotency-Key`, backoff 0,2·2^n, breaker 5 lỗi/30 s, bulkhead 32, 4xx trả nguyên, 503 `<tên>_unavailable` + `Retry-After`, 504 `<tên>_timeout`. Logic đúng (đã đọc kỹ half-open, reset khi 4xx).

Bảng mọi điểm gọi ra ngoài (grep `httpx`, `ServiceClient`, `smtplib`, `aio_pika`, `create_async_engine`, `ChatOpenAI`):

| Gọi từ → tới | Nơi | Qua ServiceClient | Timeout | Retry | Lỗi thành |
|---|---|---|---|---|---|
| account → energy | `A/services/clients.py:31`, `A/services/home.py:29` | ✔ | 2 s (authz 0,8 s, `A/routes/internal.py:60-64`) | 2 (GET) | 503/504, authz bỏ qua phần nhà |
| account → copilot, notification | `A/services/clients.py:16,46`, `A/services/account.py:106` | ✔ | 2 s | GET/Idem-Key (notification 1) | 503/504 → saga chờ |
| energy → account | `E/common/membership.py:30` | ✔ | 2 s | 2 | đóng về `daily` |
| copilot → energy (tools) | `C/services/tool_client.py:27` | ✔ | 30 s / ghi 130 s | 1, chỉ ghi có key | tool lỗi, chat vẫn trả lời |
| notification → account, energy | `N/services/clients.py:18` | ✔ | 2 s | 2 | dời lịch 30 s |
| text2sql-worker → energy export | `T/modules/text2sql/services/analytics_sync.py:137` | ✔ | 30 s | 0 (kéo lại sau 300 s) | bỏ lượt |
| **copilot → text2sql** | `C/services/tools.py:163` | ✘ (httpx trần qua `L/outbound.py:31`) | 120 s | không | `"text2sql is unreachable"` trong tool, **không 503/504, không log** |
| **energy → text2sql** | `E/modules/tools/services/tools.py:761` | ✘ | 120 s | không | chuỗi lỗi trong tool, không 503/504 |
| account → Keycloak (khách demo, saga) | `A/services/demo.py:285,326,399`, `A/services/account.py:136` | ✘ | 10 s | không inline; quét lại 1 phút→1 giờ | 503 `demo_unavailable`; saga 202 |
| account → Keycloak JWKS | `A/services/token.py:9` | ✘ (PyJWKClient) | 5 s | không | 503 `identity_provider_unavailable` |
| Envoy → Keycloak JWKS | `envoy.yaml:69-74` | — | 5 s, cache 1 h | — | 401 |
| Envoy → account ext_authz | `envoy.yaml:86` | — | 2 s | không | 503 |
| Envoy → service | `envoy.yaml:121-210` | — | 2-120 s theo route, SSE idle 150/300 s | 1 lần chỉ GET | 503/504 |
| copilot → OpenRouter LLM | `C/services/llm.py:146-188` | ✘ | 20 s, connect 5 s | đổi provider | 503 `copilot_unavailable`; đã mở luồng thì 200 + sự kiện `error` |
| copilot → guard, embeddings | `C/services/guard.py:46`, `C/services/documents.py:105` | ✘ | 10 s / 20 s | không | bỏ qua guard / lỗi |
| text2sql → LLM | `T/agent/get_chat_models.py:16-24` | ✘ (ChatOpenAI) | 60 s | **2** (`max_retries=2`) | 503 `text2sql_agent_unavailable` |
| text2sql → embeddings, Qdrant | `T/agent/get_embedding_models.py:24`, `T/.../qdrant_repository.py:26-38` | ✘ | 60 s / 30 s | không | 503 `text2sql_index_unavailable` |
| energy → OpenWeather | `E/modules/energy/services/weather.py:102` | ✘ | 5 s | không | 503 `weather_unavailable` |
| notification → SMTP | `N/services/sender.py:49` | ✘ | 20 s | hàng đợi 1/5/30 phút, tối đa 5 → `DEAD` | — |
| notification → Telegram | `N/services/sender.py:64` | ✘ | 5 s | hàng đợi như trên | — |
| mọi service → Postgres | `*/database.py` (`pool_pre_ping`) | — | mặc định asyncpg | — | 503 `database_unavailable` + `Retry-After` (`L/exceptions.py:106-125`, đăng ký ở cả 5 `main.py`) |
| → RabbitMQ | `L/events.py:64,245` | — | connect 5 s | outbox giữ, phát lại | không lộ ra caller |

- **Chỗ thiếu theo chữ đề ("mọi lời gọi")**: 2 lời gọi liên service tới text2sql. Đây là service của nhóm, nên giảng viên có thể bắt. Bên ngoài (LLM, Keycloak, SMTP) có timeout, đa số có quy tắc thử lại (hàng đợi/quét lại) — giải thích được.
- Địa chỉ service từ env: ✔ (`*_URL` trong compose; `settings.py` có default nhưng env ghi đè). Trừ upstream của Envoy (xem M4). `NOTIFICATION_URL` của api (`docker-compose.yml:272`) khai mà energy không dùng (`E/config.py:112` không có nơi gọi).
- `GET /health`: ✔ cả 5 service, đều `SELECT 1` (`A/routes/health.py:9`, `C/routes/health.py:9`, `E/routers/health.py:9`, `N/routes/health.py:9`, `T/main.py:54`). Đã gọi live trong từng container: 5/5 `{"status":"ok"}`; compose healthcheck cho 5 service + 3 worker.

### M6. Luồng nhiều bước — Triệt để

- Saga xóa tài khoản: account → energy → copilot → notification → Keycloak → xóa dòng (`A/services/account.py:35-44,103-168`). Trạng thái commit trước mỗi bước, khóa idempotency `<saga_id>:<service>`, lỗi hạ tầng → `WAIT`, hết `saga_wait_s` → **202 + saga_id** (`A/routes/user.py:85-93`), `sweep` chạy lại (`account.py:196-224`). Đây là PENDING đúng chữ đề.
- `COMPENSATED` chỉ khi energy trả 4xx (`account.py:121-126`), nhưng endpoint erase của energy luôn 202/200 (`E/modules/energy/routes/internal.py:65-82`) → nhánh này gần như chỉ xảy ra khi 422. Không có hoàn tác ngược sau khi energy đã xóa (xóa không đảo được). Vấn đáp phải nói: "chọn forward-recovery + PENDING vì xóa không hoàn tác được".
- Hoàn tác thật: tạo khách demo (account DB → Keycloak → account DB → energy đọc nhà): lỗi giữa chừng → `_undo` xóa user Keycloak + rollback; không xóa được → `ORPHAN`, sweep dọn (`A/services/demo.py:234-254,342-368`).
- Đã đo: Keycloak treo khi xóa → 202 sau 8 s, saga tự `DONE` ~2 phút (`fault-results.md:161-167`).

### M7. Container — Lẻ tẻ (trên máy nhóm: chạy)

- 5 Dockerfile (`services/{account,copilot,core,notification,text2sql}/Dockerfile`, đều `python:3.14-slim`, `alembic upgrade head && uvicorn`). `insight`, `nilm`, `replay`, `text2sql-worker` dùng lại image. Healthcheck ở compose cho tất cả trừ keycloak, qdrant.
- Stack hiện tại: 20 container Up, 18 healthy (keycloak, qdrant không có healthcheck).
- Không "một lệnh" trên clone mới:
  - `.env` phải điền ~20 biến `:?` (`docker-compose.yml:4-6,67,86-94,137,155,175,195,268-269,317,359,398,445`), kể cả `GOOGLE_CLIENT_ID/SECRET`. `.env.example` có đủ tên, giá trị rỗng.
  - `dataset/CLEAN_House*.csv` bị gitignore (`.gitignore:17`) → `seed_demo_homes` (chạy trên host bằng `uv`, `README.md:119`) không có dữ liệu → không có nhà demo → Postman và `fault_m7.sh` (dùng nhà `2`) hỏng.
  - `keycloak/providers/*.jar` bị gitignore (`.gitignore:30`) nhưng realm đặt `loginTheme: "wattprint"` (`keycloak/realm/wattprint-realm.json:5-6`) → màn đăng nhập phụ thuộc jar build từ repo web (chưa kiểm Keycloak có lùi về theme mặc định không).
  - Text2sql cần `docker compose exec text2sql python -m text2sql_service.analytics_setup` rồi ghi `TEXT2SQL_CONNECTION_ID` (`README.md:142-146`).
  - `fault-results.md:172`: `docker compose up --build` trên máy này từng lỗi bake (`additional privileges requested`); không có `COMPOSE_BAKE=false` trong `.env.example`.
  - `README.md:112` bảo mở `http://localhost:21093/docs` — nay gateway trả 404 (commit `9d9891f`).
  - `api` chạy `--reload` + mount mã (`docker-compose.yml:299-306`): cấu hình dev, nên nói rõ.

### M8. Postman và thử lỗi — Lẻ tẻ

Postman (`docs/course/soa/api/postman/`): account 15, copilot 16, energy 16, notification 13 = **60 request**, có 401/403/404/409/422 nghiệp vụ. `newman-run.txt`: 88 assertion, 0 lỗi (23+24+25+16).

Vấn đề:
- Cần `CONSENT_ENFORCED=true` (`postman/README.md`); stack đang chạy là **false** (đã kiểm `printenv` trong copilot) → các ca `chat without consent`, `voice without consent`, có thể cả `test mail without consent` sẽ đỏ nếu chạy ngay lúc demo.
- `newman-run.txt` gọi `http://localhost:11093` (60/60 dòng) — cổng trước khi đổi sang 21093 ngày 04/12; bằng chứng cũ hơn cấu hình hiện tại. Environment hiện là 21093 (`local.postman_environment.json`).
- Không có collection cho text2sql.

Thử lỗi (`fault-results.md`):

| Kịch bản | Trước xử lý | Sau xử lý | Đủ cột trước/trong/sau? |
|---|---|---|---|
| DB energy dừng | K6 (02/12): 500 văn bản, ~3,9 s, cả `/users/me` hỏng (`:90-107`) | M7: energy 503/504 JSON, account/notification vẫn 200 (`:127-138`) | K6 có đủ 3 cột; M7 chỉ có cột "trong lỗi", trước/sau gộp một câu (`:121`) |
| Keycloak treo khi xóa tài khoản | K4: 503 sau 10 s, mất dữ liệu, user phải gọi lại (`:57-68`) | 202 + saga tự DONE (`:161-167`) | ✔ có bảng trước/sau |
| Text2sql dừng/treo | K1/K2: chat 200, tool lỗi, treo đúng 120 s | không có "sau" mới; energy dừng thì text2sql vẫn trả lời (`:151-159`) | một phần |
| LLM lỗi (K5) | 200 + sự kiện `error`, không 503 | không sửa | ✘ |
| Tắt account / copilot-db / api / RabbitMQ / notification / SMTP | — (không có "trước") | có số trong lỗi + sau | không có trước-xử-lý |

→ Đủ chữ "≥2 tình huống kèm số trước và sau" (DB energy, Keycloak). Yếu: "trước" đo trên kiến trúc monolith khác (compose project `wattprint`, container `ai-agent-superset-standalone-backend-1`), dòng `:121` vẫn ghi Envoy `:11093`. `fault_m7.sh:90` dùng `down "wattprint-$1"` (tên cũ) → kịch bản `rabbitmq`/`notification` sẽ lỗi nếu chạy lại; nên là `btl-wattprint-$1`.

### B1. RabbitMQ — Triệt để

Outbox trong transaction (`L/events.py:40-51,91-124`), inbox `tb_processed_message` cùng transaction với handler (`:202-226`), quorum queue `x-delivery-limit 5` + DLX → `<queue>.dlq` (`:179-199`), `reject(requeue=True)` để đếm giao (`:257-261`), `services/core/scripts/replay_dlq.py`. Phát: account (`A/services/members.py:156,167`, `demo.py:271`), energy (`E/modules/insight/services/alerts.py:91`, `jobs.py:168`), copilot (`C/services/conversations.py:157`). Tiêu thụ: notification (`N/services/consumers.py:14-16`), energy (`E/consumers.py:24-25`), copilot (`C/consumers.py:25-26`). Đo: tắt broker/notification không mất, không trùng (`fault-results.md:141-147`). DLQ chỉ có test (`services/core/tests/test_events.py`), chưa có kịch bản demo.

### B2. JWT — Triệt để

`jwt_authn` trên `prefix: "/"` (`envoy.yaml:57-77`) kiểm chữ ký JWKS, `iss`, `aud`; route công khai tắt từng route và xóa header giả (`:123-149`). `ext_authz` trả `X-Account-Id/X-Home-*` (`:78-105`); service chỉ tin header khi có `x-gateway-key` (`:115-117`).

### B3. Circuit breaker / bulkhead — Triệt để (trừ text2sql)

Breaker + semaphore mỗi đích trong `L/http.py:61-99`; Envoy `circuit_breakers` mỗi cluster (`envoy.yaml:219-247`). Test `services/core/tests/test_http_client.py`, `services/account/tests/test_authz_budget.py`. Không bọc: text2sql, LLM, Keycloak.

### B4. CI — Có

`.github/workflows/ci.yml`: `lint` (ruff, ranh giới, sở hữu), `test` (pytest 6 thư mục `testpaths` với TimescaleDB + RabbitMQ), `text2sql` (Postgres + Qdrant). Run mới nhất 48159588027 (08/12/2026) success. Không newman, không log tập trung (chỉ access log Envoy + `X-Request-Id`).

## 3. Chỗ `requirement-map.md` sai hoặc lỗi thời

| Dòng | Ghi | Thực tế |
|---|---|---|
| 3 | "bản gốc không giữ trong repo" | `docs/course/soa/de-bai-soa.pdf` đã có |
| 3 | link `report/08-kien-truc-muc-tieu.md` | thư mục `report/` không còn (cả `docs/course/soa/README.md` cũng link `report/`) |
| 15 | account 15 endpoint | 18 route công khai; OpenAPI account thiếu 3 route khách demo mobile |
| 16 | `docker-compose.yml:392-397`, `envoy.yaml:149` | envoy ở `docker-compose.yml:492-498`; `/internal` ở `envoy.yaml:160` |
| 17 | M5 "Có" | tự liệt kê ngoại lệ (text2sql, LLM không 503/504, Envoy viết cứng) → nên là "Một phần" |
| 52 | Envoy timeout 2-30 s | nay 2-120 s (`envoy.yaml:197,202`; account 15 s) |
| 56-58 | thiếu dòng text2sql → LLM (60 s, 2 retry), embeddings, Qdrant | thêm theo bảng M5 |
| 66 | gateway trả `{"code","message"}` | `envoy.yaml:19-32` trả `{"code","detail"}` |
| 20 | M8 "Có", newman 88 assertion | đúng số, nhưng chạy ở cổng 11093 cũ và cần `CONSENT_ENFORCED=true` |
| 29 | run 47285712441 (04/12) | run mới nhất 48159588027 (08/12) |
| 76 | `gh run list -R daFoggo/wattprint-backend` | chưa kiểm tên repo; `gh run list` trong thư mục repo chạy được |

## 4. Điểm dễ mất khi demo/vấn đáp

1. **Demo "một lệnh"** (3,0 đ): nếu rebuild trên máy khác hoặc gặp lỗi bake → hỏng. Không có nhà demo nếu thiếu CSV. Khuyến nghị: demo trên stack đã build sẵn; tập trước `docker compose down && docker compose up -d` (không `-v`) và đo thời gian tới healthy; đặt `COMPOSE_BAKE=false` nếu cần.
2. **Kịch bản tắt service** (2,0 đ): nếu giảng viên chọn tắt `account` → mọi route đăng nhập 503 (trông như "sập hết"). Chuẩn bị chọn kịch bản: tắt `notification` (luồng chính vẫn chạy, tin giữ trong queue), tắt `api`/db energy (account, notification vẫn 200), tắt mailpit (202 + retry). Giải thích account là fail-closed có chủ ý.
3. **Postman đỏ khi demo** vì `CONSENT_ENFORCED=false` trên stack đang chạy.
4. **"Mọi lời gọi"**: câu hỏi "copilot gọi text2sql có breaker/retry không?" → hiện không. Cần câu trả lời hoặc sửa nhỏ.
5. **Vấn đáp từng người** (`phan-cong.md`):
   - Giang: 3 service (energy, copilot, text2sql) + lib; text2sql 198 file, 64 endpoint quản trị — phải giải thích claim ký, bản đọc, sql_guard.
   - Hà (account): phải giải thích `ext_authz`/`/internal/authz` (budget 1 s trong 2 s), saga xóa tài khoản (các trạng thái, idempotency key, 202, sweep), khách demo + `_undo`/`ORPHAN`, vì sao account down thì gateway 503.
   - Trang (notification): outbox/inbox/DLQ (`L/events.py`, nằm ngoài thư mục notification), gửi hai pha + lease 60 s + backoff 1/5/30 phút, vì sao `delivery-limit` dùng `reject` chứ không `nack`; phụ trách chương "Độ tin cậy" nên phải nắm `ServiceClient` và số liệu `fault-results.md`.
   - Lib chung `L/http.py` không có chủ trong bảng phân công.
6. Giảng viên mở DB energy thấy bảng `tb_users` cũ → hỏi "dữ liệu riêng?" (`docs/debt.md:16`).
7. OpenAPI account lệch code; text2sql OpenAPI không có 4xx → mất điểm "Thiết kế API và OpenAPI" (2,0 đ báo cáo).

## 5. Việc tối thiểu cần làm

| # | Việc | Cỡ | Cần chạy thật? |
|---|---|---|---|
| 1 | Xuất lại OpenAPI (`uv run python services/core/scripts/export_openapi.py`) để account có 3 route mới | nhỏ | không (chỉ xuất) |
| 2 | Thêm `responses=errors(...)` cho các route text2sql chính (chat/stream: 401 claim, 404 connection, 503 agent; connections: 404, 409) rồi xuất lại | nhỏ-vừa | không |
| 3 | `energy → text2sql` (`E/modules/tools/services/tools.py:761`, POST không stream): dùng `ServiceClient("text2sql", total_s=120, retries=0)`; `copilot → text2sql` (stream): ghi rõ quy tắc "không retry vì không idempotent, timeout 120 s", thêm `log.warning` và map lỗi thành `text2sql_unavailable`/`text2sql_timeout` trong kết quả tool | nhỏ | nên chạy lại K1/K2 để có số "sau" |
| 4 | Sửa `fault_m7.sh:90` thành `btl-wattprint-$1`; chạy lại toàn bộ `fault_m7.sh` trên stack hiện tại, ghi đủ 3 cột trước/trong/sau cho từng kịch bản | nhỏ (sửa) + vừa (đo ~30 phút) | **có** |
| 5 | Chạy lại newman với `CONSENT_ENFORCED=true` qua cổng 21093, thay `newman-run.txt`; hoặc đặt mặc định `CONSENT_ENFORCED=true` cho demo | nhỏ | **có** |
| 6 | Tập kịch bản demo một lệnh + tắt service (chọn 2-3 kịch bản, có script) | vừa | **có** |
| 7 | Thêm kịch bản DLQ cho demo (message hỏng → 6 lần giao → `.dlq` → `replay_dlq.py`) | nhỏ | có (để có ảnh/số) |
| 8 | Cập nhật `requirement-map.md` theo mục 3; sửa `README.md:112` (`/docs` nay 404) | nhỏ | không |
| 9 | Hướng dẫn clone mới: ghi rõ cần CSV REFIT + jar theme ngoài repo, hoặc để realm dùng theme mặc định khi thiếu jar | nhỏ | nên thử một lần trên máy sạch |
| 10 | (Tùy) Xóa bảng cũ account/copilot khỏi DB energy (`docs/debt.md:16`, cần chủ repo duyệt) | vừa | test migration |

Không kiểm: chạy pytest/newman/fault script (cấm làm hỏng stack); Keycloak có lùi về theme mặc định khi thiếu jar không; nội dung báo cáo Word.
