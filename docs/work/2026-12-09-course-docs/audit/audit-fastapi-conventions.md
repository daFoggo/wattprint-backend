# Audit quy chuẩn wattprint-fastapi (2026-12-09, chỉ đọc)

Phạm vi: AGENTS.md/CLAUDE.md, `.claude/sdlc.json`, `.claude/rules/*` (auth, copilot, data, migrations, tests, text2sql), REVIEW.md, `docs/system/**` (architecture README + target.md, database/design.md), `docs/writing-standard.md`, `docs/debt.md`, README gốc, `services/core/app/modules/README.md`, `libs/wattprint_common/README.md`, skill nội bộ (`.agents/skills` = `.claude/skills`, 45 file giống hệt; fastapi + supabase ghim trong `skills-lock.json`). `.agents/` không có rules hay sdlc.json.

Phạm vi quét: toàn bộ `services/*`, `libs/wattprint_common`, `services/core/scripts`, `envoy/`, Dockerfile, `docker-compose.yml`, `pyproject.toml`. Chưa chạy pytest, chưa đo runtime.

Cách đọc bảng: **phủ rộng?** cho biết quy chuẩn có được áp ở mọi nơi cần áp không. **đúng chuẩn?** cho biết chỗ đã áp có làm đúng theo tài liệu chính thức (FastAPI, SQLAlchemy, Envoy, RabbitMQ) và tài liệu repo không. Mức: **SC** = sai chuẩn (dùng nhưng sai), **T** = thiếu, **TH** = thừa, **D** = tài liệu lệch.

## 1. Kiểm tra máy (script có sẵn)

| Lệnh | Kết quả |
|---|---|
| `ruff check services libs tests` | All checks passed |
| `ruff format --check` | 776 files already formatted |
| `check_boundaries.py` | module boundaries ok |
| `check_ownership.py` | `{"fk":0,"sql":0,"import":0}` ownership ok |

Verify xanh nhưng script có điểm mù:

| # | Điểm mù | Bằng chứng | Mức |
|---|---|---|---|
| 1.1 | `check_ownership.py` không quét `services/notification`. Roots chỉ gồm core/app, account, copilot và text2sql, dù `SERVICE_TABLES` có mục notification. | `services/core/scripts/check_ownership.py` (ROOTS) | T |
| 1.2 | Ownership không quét `libs/` và `scripts/`. `libs/wattprint_common/outbound.py:77` `consented_sql` có raw SQL trên `public.tb_consent` của account. Hiện chỉ account dùng nó (`account routes/internal.py:106,121`). | outbound.py:77 | T |
| 1.3 | Luật `api.py` của check_boundaries chỉ áp cho modules của core/app và text2sql. Thư mục scripts có danh sách EXEMPT (eval_wappi, wappi_eval). | check_boundaries.py | T (nhẹ) |
| 1.4 | `pyproject.toml` ruff `force-exclude` loại alembic/versions của core, notification và text2sql, nhưng không loại account và copilot. AGENTS.md chỉ nói về core. Hiện vô hại vì các file đó đã được format. | pyproject.toml [tool.ruff] | D |

## 2. Bảng quy chuẩn và mức tuân thủ

| # | Quy chuẩn (nguồn) | Phủ rộng? | Đúng chuẩn? | Vi phạm (đường dẫn:dòng) | Mức |
|---|---|---|---|---|---|
| C1 | Lỗi qua `AppError` có `code` (target 7.1, libs errors) | Gần đủ | Không | `HTTPException` bỏ qua AppError: core `tools/routes/export.py:21` (401), `:99` (404); `tools/routes/internal.py:56,60,67`. Body không có `code`. | SC |
| C2 | Service key sai → 403 (`identity.ServiceKeyError`) | Có | Lệch | `export.py:21` trả 401 cho cùng tình huống | SC |
| C3 | Thân 422 thống nhất (libs `ValidationBody`) | Không | Không | text2sql `main.py:60-69` có handler 422 riêng: `detail` là chuỗi, code `validation_error`. Thêm handler bắt mọi Exception thành 500. | SC |
| C4 | Route raise AppError phải khai báo `responses={4xx: ErrorBody}` (target 7.1) | Có test `tests/contract/test_openapi_errors` | Đúng | Chưa thấy vi phạm ngoài C1 | – |
| C5 | Mọi lời gọi đồng bộ đi qua `http.py` ServiceClient (target §4) | Không | Một phần | Có dùng: account `clients.py`, copilot `tool_client.py`, core `common/membership.py`, notification `clients.py`, text2sql `analytics_sync.py:137`. Không dùng: energy→text2sql `core tools/services/tools.py:742-772` (`outbound.client("text2sql", timeout=120)`, httpx thô, không breaker/bulkhead/request-id); copilot→text2sql `copilot tools.py:163`; account→Keycloak `demo.py:285,326,399`, `account.py:136`. `requirement-map.md` tự thừa nhận điều này, mâu thuẫn với "mọi lời gọi". | T |
| C6 | ServiceClient dùng đúng (breaker giữ trạng thái giữa các lời gọi) | – | Không | `text2sql analytics_sync.py:137` tạo ServiceClient mới mỗi lần pull, nên breaker không bao giờ nhớ lỗi. Dùng `retries=0`, trong khi target §4 ghi "text2sql→energy retry 2, backoff". | SC |
| C7 | Retry chỉ cho request idempotent | Có | Đúng | `http.py` chỉ retry GET hoặc request có Idempotency-Key. Mọi POST ghi đều có key: `account.py:106-111` (`{saga.id}:{service}`), `tool_client.py:62-67` (chỉ WRITES). | – |
| C8 | Breaker "mở sau 5 lỗi liên tiếp" (target §4) | – | Không | `libs http.py` gọi `_failed()` trong mỗi lần thử, nên 1 lời gọi 3 lần thử bị đếm 3 lỗi và breaker mở sau khoảng 2 lời gọi. Ở trạng thái half-open, lần thử đầu lỗi làm breaker mở lại nhưng vòng lặp vẫn retry tiếp. | SC |
| C9 | Bulkhead fail-fast | Có | Đúng | `_slots.locked()` | – |
| C10 | Cache membership (fail-closed, 30 s) | Có | Gần đúng | `core common/membership.py` có `_cache` dict không giới hạn, không evict | SC (nhẹ) |
| C11 | Phân loại lỗi "upstream unavailable" thống nhất | Không | Lệch | Tuple UNAVAILABLE của account có `HTTPStatusError`, của notification `clients.py` thì không. `weekly.py:44` gọi `raise_for_status` nên lỗi rơi ra ngoài. | SC |
| C12 | Outbox: emit trong cùng transaction nghiệp vụ (target §5) | Có, 5/5 điểm | Đúng | `account demo.py:271`, `members.py:154,167`, `copilot conversations.py:157`, core `insight alerts.py:89`, `jobs.py:166`. Không có publish trực tiếp nào ngoài script `replay_dlq`. | – |
| C13 | Inbox/consumer: poison message vào DLQ | Có | Không | JSON hỏng hoặc thiếu `event_id` bị `reject(requeue)` cho tới khi hết `x-delivery-limit` (6 lần), thay vì vào DLQ ngay. `libs events.py`. | SC |
| C14 | Publisher confirm + mandatory | Một phần | Một phần | Có confirms, không có `mandatory` (shortcut `events.py:80,97`). prefetch=1 (shortcut). | T |
| C15 | ID dùng uuidv7 (design.md) | Gần đủ | Lệch | `events.emit` dùng `uuid4` | SC (nhẹ) |
| C16 | Một vòng reconnect consumer dùng chung | Không | Lệch | Code lặp lại ở `core consumers.py:41`, `copilot consumers.py:49`, `notification worker.py:17`. Backoff không reset sau một lần chạy thành công. | TH (trùng lặp) |
| C17 | Bảng outbox/inbox: mỗi service có model | Không | Lệch | Core có ORM `app/models/events.py`. Account, copilot và notification chỉ tạo bằng DDL thô trong alembic. | D |
| C18 | Helper idempotency dùng chung | Không | – | `copilot idempotency.py` chép từ `core common/erase.py` (đã ghi trong debt) | TH |
| C19 | Health phản ánh phụ thuộc và worker (target §9) | Một phần | Không | Mọi service chỉ chạy `SELECT 1` (account/copilot/core `routers/health.py`, notification `routes/health.py`, text2sql `main.py:54`). Notification chạy sender, weekly scheduler và 3 consumer trong process API (`worker.py`) mà không có heartbeat, nên health báo xanh khi các vòng này đã chết. Core và text2sql có file heartbeat. | SC |
| C20 | compose: healthcheck + `depends_on: service_healthy` cho mọi service (target §9) | Không | – | keycloak, qdrant, mailpit không có healthcheck. text2sql phụ thuộc qdrant chỉ bằng `service_started`. | T |
| C21 | Dockerfile "chỉ copy libs/ và mã của mình" (target §9) | Không | – | account Dockerfile copy `services/core/scripts/demo_homes.toml`. Mọi image `uv sync --locked` trên một pyproject chung nên kéo cả lightgbm, pandas, pgvector. | SC |
| C22 | Mỗi cặp service có X-Service-Key riêng (target §8) | Không | – | Toàn hệ thống dùng một `INTERNAL_SERVICE_KEY` chung | T |
| C23 | Envoy retry chỉ cho lỗi kết nối | Có | Không | `envoy/envoy.yaml:168,175,185,208` dùng `retry_on: "connect-failure,refused-stream,unavailable"`. `unavailable` là điều kiện gRPC, không tác dụng với HTTP 503. | SC |
| C24 | Envoy xoá header giả mạo | Một phần | Đúng nơi có | Chỉ route public xoá header. Route bảo vệ dựa vào ext_authz luôn echo đủ 8 header, nên chỉ có một lớp phòng thủ. | T |
| C25 | ext_authz fail-closed | Có | Đúng | `failure_mode_allow: false`, `status_on_error 503` | – |
| C26 | CORS preflight | Có | Lệch | Preflight của mọi path, kể cả account và copilot, đi tới cluster api (`envoy.yaml:155-158`) | SC (nhẹ) |
| C27 | Timeout chuỗi phải nhỏ dần | – | Rủi ro | copilot write total 130 s × 2 lần thử, trong khi Envoy chat `idle_timeout` là 150 s | SC |
| C28 | Phân lớp route → service → repository (rules text2sql, modules README) | Không | – | Truy vấn SQL/ORM ngay trong route (khoảng 20 dòng): `account routes/internal.py:77,85,103,120,121,136,139`, `notification routes/internal.py:17`, core `energy/routes/internal.py:36`, `tools/routes/internal.py:65`, `export.py:76`, `insight/routes/internal.py:32`, `copilot routes/internal.py:43`, cùng home/watches/plans. text2sql `router_ingestion.py:55,67` gọi repository trực tiếp. | SC |
| C29 | Repository không commit | Có | Đúng | 0 vi phạm | – |
| C30 | Có lớp repository | Không đều | – | copilot, notification: không có. account: 1 (`repo_user.py`), nhưng services select trực tiếp (account.py 7, demo.py 7, members.py 3). core expect/nilm/tools: không có. | T |
| C31 | Mỗi module có `models/ schemas/ services/ routes/ api.py` (modules README) | Không | – | tools không có models, nilm không có routes/schemas, router ops đăng ký nhưng rỗng | D |
| C32 | Đặt tên file (`model_`, `repo_`) | Không | – | text2sql có 21 model không tiền tố, dùng `router_` (service khác không dùng), repository trộn 3 kiểu `x.py`/`repo_x.py`/`x_repository.py`. core `app/models` có 4 file không tiền tố. | D |
| C33 | Tên config và setting | Không | – | core dùng `config.py`, service khác dùng `settings.py`. notification dùng `notification_database_url`, service khác dùng `database_url`. `DbSession` nằm ở core `dependencies.py`, nơi khác nằm ở `database.py`. | D |
| C34 | Tên bảng `tb_` số ít (design.md) | Không | – | text2sql dùng số nhiều (`tb_business_canvases`…), có ngoại lệ `tb_users`, copilot dùng `ai_*` | D |
| C35 | Tên file migration `YYYYMMDD_<rev12>_<slug>.py` | Có, 5/5 cây | Đúng | – | – |
| C36 | FastAPI skill: `Annotated`, không `= Depends(`, không `on_event`, không Pydantic v1 | Có | Đúng | 0 vi phạm | – |
| C37 | SSE dùng `EventSourceResponse` (fastapi skill) | Không | Lệch | `StreamingResponse` text/event-stream ở `copilot routes/copilot.py:67,246`, core `energy/routes/dashboard.py:107`, text2sql `router_data_dictionary.py:75`, `router_chat.py:45` | SC (nhẹ) |
| C38 | Không chặn event loop | Gần đủ | Cần kiểm | SMTP và LightGBM fit đã chạy trong `to_thread`. `predict()` chạy trực tiếp trên loop ở `expect/services/device.py:239`, `insight plans.py:281,304`. `billing/services/device_forecast.py:28-31` ghi "each takes seconds of LightGBM" (có cache theo process). | SC (cần kiểm) |
| C39 | `except Exception` chỉ ở biên vòng worker | 45 chỗ | Phần lớn đúng | Đã xem: `pii_masker.py:135`, `copilot copilot.py:37`, `tools internal.py:70` (rollback, đánh dấu failed, raise lại): đúng. `copilot internal.py:41-48` erase không nguyên tử (commit trước khi xoá log outbound), nhưng idempotent khi retry. text2sql catch-all 500 trùng với handler libs. | SC (nhẹ) |
| C40 | Đọc `tb_reading` thô chỉ ở các ngoại lệ trong data.md | Gần đủ | – | `retention.py:8,33` là truy vấn màn hình đọc raw, có comment shortcut nhưng không nằm trong danh sách ngoại lệ của data.md. meter.py:253,272 và nilm runner thì hợp lệ. | T |
| C41 | Ghi `tb_reading` chỉ qua ingest | Có | Đúng | `ingest.py:68,224` + migration seed (đã ghi trong tài liệu) | – |
| C42 | Mỗi `shortcut:` có mục trong debt.md (data.md) | Không | – | 32 comment shortcut, khoảng 22 chưa có trong debt.md: account `demo.py:46`, `members.py:33`; copilot `copilot.py:149`, `documents.py:21,122`, `upkeep.py:30`, `voice.py:126`; core `expect_model` (alembic):47, `billing history.py:18`, `energy dashboard.py:86`, `devices.py:15`, `retention.py:33`, `home.py:125`, `cycles.py:21`; scripts `check_ownership.py:21`, `eval_wappi.py:252`, `replay_dlq.py:22`, `replay_refit.py:121`, `wappi_judges.py:11`; libs `events.py:80,97,243`, `outbound.py:128` | T |
| C43 | libs không đọc env, không có Settings toàn cục (libs README) | Không | – | `db_roles.py:17,21,22` đọc `os.environ`. `runtime.settings` là biến toàn cục của module. `outbound.py` có party `telegram` không ai dùng (notification `sender.py:64` tự dùng httpx). | SC/TH |
| C44 | Test schema parity (tests.md) | Có (account, copilot như luật yêu cầu) | Đúng | – | – |
| C45 | tests.md: "import trong fixture" | – | Code khác luật | `core conftest.py:44` import `app.database` ở mức module sau khi đổi URL, có assert canh ở `:48`. Code an toàn, luật đã cũ. | D |
| C46 | Bảng legacy xoá "sau 2026-12-10" (debt.md) | – | Còn | ORM `tb_user_preference` (`core app/models/user_preference.py`), `tb_notification_log` (`insight model_notification_log.py`) vẫn còn. Hạn là ngày mai. | T |

## 3. Tài liệu mâu thuẫn hoặc cũ

| # | Mâu thuẫn | Vị trí |
|---|---|---|
| D1 | README nói "Kiểm tra: http://localhost:21093/docs", trong khi chính nó nói Envoy trả 404 cho /docs | `README.md:112` vs `:20`, `:232` |
| D2 | Link chết tới `docs/course/soa/report/07-gateway-envoy.md`, `08-kien-truc-muc-tieu.md` (thư mục report không tồn tại) | `docs/system/architecture/README.md:5`, `target.md:294,342` |
| D3 | Target §4 ghi "mọi lời gọi qua http.py" và "text2sql retry 2". Code có 4 cạnh không dùng ServiceClient, text2sql dùng retries=0. Cạnh energy→text2sql không có trong bảng §4 và sơ đồ. | target.md §4 |
| D4 | Target §8 ghi X-Service-Key riêng từng cặp. Thực tế dùng một khoá chung. | target.md §8 |
| D5 | modules README: "mỗi module có…" và hàng energy thiếu dependency insight | `services/core/app/modules/README.md` |
| D6 | design.md có hai mục "chép từ doc cũ, chưa chạy lại", vi phạm writing-standard rule 3 | `design.md:137,176` |
| D7 | `outbound.py:16` "External addresses live only in app/config.py": comment đã cũ | libs |
| D8 | tests.md (import trong fixture) và data.md (danh sách ngoại lệ đọc raw) cũ so với code | `.claude/rules/` |
| D9 | Tên gọi lệch: `services/core` = "energy" = container `api` | README, compose, target |
| D10 | debt.md trộn tiếng Anh và tiếng Việt | `docs/debt.md` |
| D11 | ruff exclude áp cho 3/5 cây alembic, AGENTS.md chỉ nhắc core | pyproject, AGENTS.md |

Các số liệu đã kiểm và đúng: design.md ghi 64 revision (3/32/9/20) và 40 bảng ORM.

## 4. Xung đột stack vs kiến trúc (để chủ dự án quyết)

| # | Xung đột | Vì sao | Lựa chọn đề xuất (chưa quyết) |
|---|---|---|---|
| X1 | ext_authz cần route catch-all mọi method (`account internal.py:69` `api_route` ALL) và thêm 1 hop cho mỗi request. Account sập thì mọi route đã đăng nhập trả 503. | Envoy ext_authz HTTP gửi nguyên method và path | (a) giữ nguyên và ghi rõ SPOF; (b) jwt_authn tại Envoy + kiểm membership trong service (đã có `membership.py`), bỏ ext_authz; (c) bật cache ext_authz |
| X2 | Breaker nằm trong app. `outlier_detection` của Envoy vô dụng vì mỗi cluster chỉ có 1 host. | Topology 1 replica | Giữ breaker app nhưng sửa cách đếm (C8). Ghi rằng Envoy không làm breaker. |
| X3 | `retry_on` có giá trị chỉ dành cho gRPC | Cấu hình Envoy | Đổi sang `connect-failure,refused-stream,reset` hoặc thêm `retriable-status-codes: 503` cho GET. Cần quyết có retry 503 qua gateway không. |
| X4 | FastAPI không có vòng đời consumer RabbitMQ, nên consumer chạy như task trong lifespan của process API và health không thấy chúng | Đặc tính FastAPI/uvicorn | (a) tách process worker riêng (như core/text2sql); (b) giữ trong process và thêm heartbeat vào health |
| X5 | Một lock uv chung nên mọi image chứa mọi dependency, trái với "mã riêng" | uv single project | (a) uv workspace, mỗi service một pyproject; (b) giữ nguyên và sửa câu chữ trong target §9 |
| X6 | Alembic chạy khi container khởi động, cho mọi replica | Lối tắt dev | Job migrate riêng (init container hoặc one-shot service) khi lên HA |
| X7 | SSE qua `StreamingResponse` so với `EventSourceResponse` của FastAPI mới, và idle timeout của Envoy | Code có trước tính năng | Chuyển sang EventSourceResponse (có ping keep-alive), căn timeout theo C27 |
| X8 | TimescaleDB + alembic: phải viết migration tay, loại khỏi formatter. Refresh continuous aggregate không chạy được trong transaction. | Giới hạn autogenerate | Giữ. Thống nhất exclude cho cả 5 cây (D11). |
| X9 | RabbitMQ quorum: `x-delivery-limit` đếm cả poison, reject/requeue | Ngữ nghĩa quorum queue | Phân loại lỗi: lỗi parse/schema → `reject(requeue=False)` vào DLQ ngay. Lỗi tạm thời → requeue. |
| X10 | Keycloak re-import realm làm đổi `sub` và mất liên kết user | Hành vi Keycloak | Ghim id user trong realm export, hoặc khớp user theo email khi migrate |
| X11 | Shape 422 mặc định của FastAPI so với body AppError: text2sql tự đi đường riêng | FastAPI có sẵn handler | Dùng handler của libs cho mọi service, xoá handler riêng của text2sql |
| X12 | LightGBM đồng bộ chạy trên event loop | Thư viện CPU-bound | `to_thread` cho predict, hoặc tính trước trong job theo giờ của insight worker (debt đã gợi ý) |
| X13 | Khoá service dùng chung so với khoá theo cặp | Độ phức tạp quản lý secret | (a) khoá theo cặp; (b) sửa target §8 cho khớp thực tế |

## 5. Mức nhất quán theo service

| Service | Điểm (1-5) | Điểm mạnh | Lệch chính |
|---|---|---|---|
| core | 4 | Đủ lớp, heartbeat worker, outbox ORM, kiểm tra boundaries | HTTPException ở tools (C1/C2), dùng `config.py`, gọi text2sql bằng httpx thô (C5), LightGBM chạy trên loop (C38), bảng legacy (C46) |
| account | 3 | Saga có idempotency key, outbox nguyên tử | SQL trong route và service, repository mỏng (C28/C30), Keycloak bằng httpx thô, Dockerfile copy file của core (C21) |
| copilot | 3 | ServiceClient có WRITES idempotent | Không có repository, chép helper idempotency, timeout 130 s × 2 so với 150 s (C27), SSE bằng StreamingResponse |
| notification | 2.5 | Đơn giản, emit đúng | Ngoài vùng quét của check_ownership (1.1), không heartbeat dù có 5 vòng nền (C19), tên setting DB lệch, `api.py` ở gốc service, phân loại lỗi upstream lệch (C11) |
| text2sql | 2 | Có repository, test riêng | Bảng số nhiều, tiền tố `router_`, repository đặt tên 3 kiểu, handler 422/500 riêng (C3), ServiceClient tạo mỗi lần + retries=0 (C6), route gọi repo trực tiếp, thông báo lỗi tiếng Việt |
| libs/wattprint_common | 3 | Outbox/inbox đúng ngữ nghĩa transaction, retry chỉ cho idempotent, bulkhead fail-fast | Breaker đếm theo lần thử (C8), poison không vào DLQ (C13), đọc env (C43), giữ SQL riêng của account (1.2), party telegram thừa, emit dùng uuid4 |

## 6. Gom theo mức

| Mức | Số | Mục |
|---|---|---|
| Sai chuẩn (dùng nhưng sai) | 17 | C1, C2, C3, C6, C8, C10, C11, C13, C15, C19, C21, C23, C26, C27, C28, C37, C38 (cần kiểm), C39 (nhẹ), C43 |
| Thiếu | 13 | 1.1, 1.2, 1.3, C5, C14, C20, C22, C24, C30, C40, C42, C46 |
| Thừa | 4 | C16 (vòng reconnect lặp), C18 (helper idempotency chép), C43 (party telegram), text2sql catch-all 500 (C39) |
| Tài liệu lệch | 16 | D1-D11, C17, C31-C34, C45, 1.4 |

Ưu tiên sửa (theo rủi ro thật):
1. C8: breaker đếm theo lần thử nên mở quá sớm.
2. C13: poison message lặp 6 lần.
3. C19: health của notification mù với worker.
4. C23: retry_on của Envoy không có tác dụng với HTTP.
5. C27: timeout chồng nhau.
6. C1 và C3: hợp đồng lỗi.
7. 1.1: notification ngoài check_ownership.
8. C46: hạn xoá bảng legacy.

Chưa làm: chưa chạy pytest, chưa kiểm Envoy/RabbitMQ live, chưa đo thời gian LightGBM predict (C38 đánh dấu cần kiểm). Số dòng có thể lệch ±1 do đọc qua grep.
