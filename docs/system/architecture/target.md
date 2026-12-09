# Kiến trúc đích của WattPrint (bản chốt)

Trạng thái (2026-12-04): **M0-M7 đã làm**; newman chưa chạy trong CI. Phần "hiện trạng" trong tài liệu là hệ thống **trước khi tách**, kiểm ngày 2026-12-02; hệ thống đang chạy: [README.md](README.md). Bằng chứng file:line ở [research.md](../../work/2026-12-02-soa-final/research.md). Mục 12 liệt kê điều chưa kiểm. Đề bài đòi: ≥3 service nghiệp vụ có mã và dữ liệu riêng, gateway, timeout/thử lại, luồng hoàn tác, Docker một lệnh, Postman, điểm cộng RabbitMQ/JWT/breaker/CI; ngôn ngữ và stack tự chọn. Mỗi quyết định dưới đây xuất phát từ một bài toán của sản phẩm, rồi mới đối chiếu với đề (mục 11).

## 1. Những điều đã chốt

| # | Quyết định | Vì sao (bằng chứng) | Đã loại |
|---|---|---|---|
| D1 | Giữ Python/FastAPI và Keycloak | 1070 test xanh, web và Expo đã nối; viết lại không giải quyết bài toán nào | Node/Express |
| D2 | **Năm service**: account, energy, copilot, notification, text2sql | Ranh giới dữ liệu thật: 12 khóa ngoại chéo database (sau khi đặt `tb_suggestion*` và `tb_savings_measure` cạnh dữ liệu chúng tham chiếu) và 14 câu SQL chéo nhóm (mục 3), không phải chia theo mô-đun cho đẹp | Ba service; tách nhỏ energy |
| D3 | **Energy giữ nguyên một khối** (api, insight, nilm, replay là bốn process của một service) | NILM ghi ước tính, checkpoint và trạng thái chạy trong một giao dịch (runner.py:260-278); bốn mô-đun đọc ước tính; một nhà ~105k số đo/ngày (design.md:158, chưa đo lại). Tách là sao chép dữ liệu khối lượng lớn hai chiều | Tách nilm, insight, billing |
| D4 | **Tách service thông báo** | SMTP chạy trong giao dịch có khóa dòng, 20 s mỗi người (mail.py:214-250); claim rồi mới gửi nên commit lỗi là gửi lại (:247-259); Telegram không thử lại và không kiểm đồng ý (notify.py:15-40); thư đọc thô bảng account và energy (mail.py:175,224,265,312); chưa có push, trạng thái gửi, locale | Để trong insight |
| D5 | **Mỗi service một database riêng** (4 Postgres + text2sql có DB sẵn) | Yêu cầu của đề và của người dùng; cho phép demo "tắt DB của một service, các service khác sống" | Một instance nhiều schema |
| D6 | Gateway **Envoy**: định tuyến, JWT, tra quyền theo nhà (ext_authz), timeout theo route, breaker/bulkhead, request id | Tách service thì cần một cổng; membership hôm nay đọc DB ở một chỗ (home/dependencies.py:13-21) nên đổi một chỗ; chưa có request id nào | Kong, Nginx, mỗi service tự kiểm JWT |
| D7 | **RabbitMQ** cho: cảnh báo → thông báo, phản hồi/NILM lag → Telegram, dọn dữ liệu cá nhân (rời nhà, hạ mức, khách hết hạn) | Bên phát không chờ bên nhận; không được mất; hôm nay là vòng poll 60 s và tác dụng phụ trong giao dịch. Không dùng cho số đo, SSE, dữ liệu cho text2sql | Poll DB; Kafka |
| D8 | Saga bằng HTTP cho **xóa tài khoản** (người dùng đang chờ); **khách demo** có trạng thái chờ ORPHAN | account.py:61-73 commit rồi mới gọi Keycloak; demo.py:183-189, 209-225 rò tài khoản Keycloak | Saga qua hàng đợi (người dùng chờ 204) |
| D9 | **Text2SQL có bản đọc riêng**, kéo theo watermark qua HTTP | Text2SQL sinh SQL tự do nên cần bảng; không được trỏ vào DB của energy; text2sql đã có worker nạp với hàng đợi Postgres (worker.py:60-90) | Đọc view copilot_ro trên energy-db; đẩy qua broker |
| D10 | Mọi POST được thử lại phải mang Idempotency-Key; mọi sự kiện đi qua outbox, mọi consumer ghi inbox cùng giao dịch | Giao ít nhất một lần là bản chất của broker và của thử lại | Cố gắng "chính xác một lần" |

## 2. Bức tranh

![Envoy trước account, energy, copilot, notification; text2sql; RabbitMQ; năm database](../diagrams/target-architecture.svg)

*Hình 1. Cổng 21093 chỉ còn Envoy mở ra ngoài.*

| Service | Sở hữu | Route công khai | Process | Ghi chú |
|---|---|---|---|---|
| **account** | người dùng, đồng ý, thành viên, lời mời, khách demo, xóa tài khoản, Keycloak admin, **tra quyền cho gateway** | 18 trong OpenAPI: demo 6, `/users/me` và đồng ý 6, nhà, lời mời, thành viên 6 (thêm 3 route `/internal` ngoài OpenAPI; đếm lại: `rg -c '^@router\.' services/account/account_service/routes`) | account-api (vòng outbox, quét saga, quét khách trong lifespan) | từ mô-đun auth và nửa thành viên của home |
| **energy** | nhà, thiết bị, số đo, hóa đơn, dự báo, NILM, cảnh báo, theo dõi, kế hoạch tiết kiệm, thời tiết | 30: home 5, energy 7, billing 4, expect 1, insight 13 | energy-api, insight, nilm, replay | từ home (hồ sơ), energy, billing, expect, ops, nilm, insight |
| **copilot** | hội thoại Wappi, tin nhắn, công cụ, giọng nói, tài liệu (pgvector), gợi ý | 9 | copilot-api | công cụ dữ liệu gọi energy qua HTTP |
| **notification** | tùy chọn thông báo, hàng gửi, nhật ký gửi ra ngoài, SMTP, Telegram, (sau này push) | 4: GET/PATCH `/users/me/preferences`, GET `/notifications`, POST `/notifications/test` | notification (consumer + vòng gửi trong lifespan) | **chỉ service này nói chuyện với SMTP và Telegram** |
| **text2sql** | sinh và chạy SQL, bản đọc số liệu, từ điển, vector | giữ nguyên API cũ | backend, ingestion-worker | `services/text2sql`; dữ liệu kéo từ energy |

Phân công gợi ý cho nhóm 3 người (để mỗi người trả lời vấn đáp phần của mình): một người giữ account và notification (danh tính, saga, RabbitMQ), một người giữ energy (nặng nhất, nhưng phần lớn là mã sẵn có), một người giữ copilot và text2sql. Chỉ là gợi ý.

Route công khai sau khi tách, không kể `/health`: account 18 + energy 30 + copilot 9 + notification 4 = 61; text2sql khai thêm 63 route riêng (đếm lại bằng `docs/course/soa/api/openapi-*.json`). Hai route tùy chọn thông báo giữ nguyên đường dẫn nên web và Expo không đổi.

## 3. Dữ liệu

![Mỗi service một database; text2sql kéo số liệu của energy qua HTTP](../diagrams/target-data.svg)

*Hình 2. Không service nào đọc hay ghi database của service khác.*

| Database | Dịch vụ | Bảng |
|---|---|---|
| account-db (PostgreSQL) | account | tb_users, tb_consent, tb_home_member, tb_home_invite; mới: tb_deletion_saga, tb_guest_provision, tb_outbox |
| energy-db (TimescaleDB) | energy | tb_home, tb_meter, tb_device, tb_series, tb_reading, tb_device_estimate, aggregate liên tục, hóa đơn, expect, nilm, ops, tb_alert, tb_alert_feedback, tb_watch, tb_savings_plan, tb_cohort_stat, thời tiết, cat_*, etl.*, tb_suggestion, tb_suggestion_feedback, tb_savings_measure (tham chiếu tb_suggestion, alert và device; view copilot_ro và `energy/services/erase.py:21` đã đọc/xóa chúng), tb_outbound_log (của energy); view nội bộ copilot_ro và tb_scope_token cho theo dõi tùy chỉnh (watches.py:96-130); mới: tb_outbox, tb_processed_message, tb_idempotency, tb_erased_home |
| copilot-db (PostgreSQL + pgvector) | copilot | ai_conversation, ai_message, ai_speech, ai_tool_call, tb_document, tb_chunk, tb_outbound_log; mới: tb_outbox, tb_processed_message, tb_idempotency |
| notification-db (PostgreSQL) | notification | tb_preference (từ tb_user_preference), tb_notification (từ tb_notification_log, thêm trạng thái), tb_outbound_log; mới: tb_processed_message, tb_idempotency |
| text2sql-db (PostgreSQL 18 + Qdrant) | text2sql | bảng sẵn có của text2sql; mới: schema analytics (bản đọc) |

**Mười hai khóa ngoại chéo database phải thành cột id thường** (kèm đường dọn khi xóa, vì mất xóa dây chuyền):

| Khóa ngoại | Đường dọn thay thế |
|---|---|
| tb_home_member.home_id, tb_home_invite.home_id → tb_home | nhà chỉ bị xóa trong saga xóa tài khoản chủ nhà (account.py:58): energy xóa nhà ở bước 2, account xóa thành viên và lời mời ở bước 5. Chưa tìm thấy đường xóa nhà nào khác (kiểm ở M5) |
| tb_watch.user_id, tb_savings_plan.user_id, tb_alert_feedback.user_id → tb_users | endpoint `erase` của energy |
| tb_notification_log.user_id, tb_outbound_log.user_id/.home_id (mỗi service một nhật ký riêng) | `erase` của từng service |
| tb_scope_token.home_id | chỉ energy còn ghi và đọc (theo dõi tùy chỉnh); copilot thôi ghi, gửi claim ký cho text2sql (mục 7.5) |
| ai_conversation.home_id/.user_id | `erase` của copilot và sự kiện `account.member.removed` |
| tb_suggestion_feedback.user_id (tb_suggestion.* và tb_savings_measure.suggestion_id nay cùng ở energy-db nên không còn chéo; hôm nay chưa có mã nào ghi hai bảng suggestion, kiểm ở M4.1) | `erase` của energy |
| tb_user_preference.user_id → tb_users (chuyển sang notification-db) | `erase` của notification |

**Năm chỗ chéo bằng ORM** (bản kiểm đếm FK/SQL/import ở trên bỏ sót; M0.2 phải quét cả `select(Model)` của mô-đun khác):
- `energy/routes/dashboard.py:79`: SSE đọc `HomeMember` mỗi 3 s để ngắt khi thành viên bị hạ xuống `daily`. Sau tách: gọi `GET /internal/users/{id}/membership` (cache 30 s); thành viên bị hạ mất quyền giờ trong tối đa 30 s trên luồng đang mở (luồng mới bị chặn ngay bởi `ext_authz`).
- `copilot/services/chat.py:325,342`: copilot đọc `HomeMember` và `Home.ai_detail` (qua `ai_detail()`). Sau tách: mức chi tiết lấy từ `X-Home-Detail`; `ai_detail` do energy trả trong kết quả công cụ/hồ sơ nhà.

- `auth/services/demo.py:131` (`read_home` của account trả `Home` của energy): đổi sang energy `GET /internal/homes/{id}` (hồ sơ + `ai_detail`).
- `insight/services/jobs.py:14,178-182` (`upkeep` gọi `prune_speech`, `prune_scope_tokens`, `outbound.prune`): `prune_speech` về copilot, `prune_scope_tokens` ở energy, mỗi service tự dọn sổ gửi của mình.
- `scripts/eval_wappi.py:24-28,295` đọc `Conversation` và `HomeMember` trong một script: tách theo service hoặc đọc qua API.

**Bốn việc dữ liệu khác:**
- Mô-đun home tách đôi: thành viên và lời mời sang account (mô-đun mới `membership`); hồ sơ nhà ở energy. GET `/homes/current` ghép hồ sơ với vai trò từ header gateway.
- **Mart `ai.dim_*`/`ai.fact_*`** có người đọc là copilot cũ qua `ai.fact_estimate_1m` (design.md:78); với bản đọc riêng của text2sql, mart này có thể bỏ cùng đoạn xóa thô ở account.py:43-46. **Chưa kiểm ai còn đọc**: kiểm ở mốc M5 trước khi bỏ.
- Tên bảng, hàm và role của copilot_ro giữ nguyên trong energy-db làm hợp đồng cho theo dõi tùy chỉnh (theo dõi chạy định kỳ trong `insight` ngay cạnh dữ liệu; gọi text2sql từ job nền 1 phút sẽ buộc job phụ thuộc một service LLM, nên chấp nhận hai bản view có test hợp đồng); schema analytics của text2sql dựng **cùng tên view, cùng cột**, có test hợp đồng so khớp (SQL đã lưu của theo dõi được sinh trên analytics nhưng chạy trên copilot_ro).
- Chuyển dữ liệu: mỗi service một cây alembic riêng (`alembic/<service>/`), bản gốc là ảnh chụp lược đồ hiện tại của riêng nó; script `scripts/split_db.py` chép bảng theo danh sách và đối chiếu số dòng trước khi cắt (đã chạy ở M5 rồi gỡ, xem lịch sử git).

## 4. Hợp đồng đồng bộ (HTTP trong mạng nội bộ)

Mọi lời gọi đi qua `libs/wattprint_common/wattprint_common/http.py`: GET và POST có `Idempotency-Key` được thử lại tối đa 2 lần có backoff; mất kết nối → 503 `<svc>_unavailable` kèm `Retry-After`; quá hạn → 504 `<svc>_timeout`; 4xx của bên kia giữ nguyên. Mỗi đích có breaker và bulkhead (`asyncio.Semaphore`, đầy thì 503 ngay). Breaker đếm theo **lần thử**, không theo lời gọi: 5 lần thử hỏng liên tiếp mở 30 s (`http.py:73-77`, `breaker_failures=5`), nên một GET hỏng hết 3 lần thử (1 + 2 thử lại) và hai lời gọi hỏng là đủ mở. Hết 30 s, một lời gọi đi thử; thử hỏng thì mở lại và dừng ngay vòng thử lại của lời gọi đó (`http.py:61-71,117`). Ngoại lệ có chủ ý: luồng SSE copilot → text2sql dùng httpx stream vì `ServiceClient.request` trả cả response (`shortcut:` ở `copilot_service/services/tools.py:186`, ghi ở `docs/debt.md`), còn energy → text2sql (`tools/services/tools.py:737-745`) và text2sql → energy (`analytics_sync.py:141-148`) đi qua `ServiceClient` với `retries=0`. Địa chỉ từ `ACCOUNT_URL`, `ENERGY_URL`, `COPILOT_URL`, `NOTIFICATION_URL`, `TEXT2SQL_URL`, `RABBITMQ_URL`; `/internal/*` xác thực bằng `X-Service-Key` và không bao giờ ra gateway. Mọi lời gọi chuyển tiếp `X-Request-Id`.

| Từ → tới | Lời gọi | Timeout (nối / tổng) | Thử lại | Khi lỗi |
|---|---|---|---|---|
| Envoy → account | GET `/internal/authz` (ext_authz) | 0,5 / 2 s | 0 | 503; route công khai và `/health` không đi qua |
| notification → account | GET `/internal/homes/{id}/recipients` (email, vai trò, mức chi tiết, trạng thái đồng ý `email`, đang hoạt động), gọi ở pha 2 ngay trước khi gửi | 0,5 / 2 s | 2 | hẹn lại hàng gửi, không tính `attempts` |
| notification → account | GET `/internal/users/{id}/recipient` (email, đang hoạt động, vai trò, đồng ý `email`, nhà; thư tuần, gọi ngay lúc gửi như `recipients`) | 0,5 / 2 s | 2 | hẹn lại hàng gửi, không tính `attempts` |
| notification → energy | GET `/internal/homes/{id}/weekly-summary?week=` (kWh tuần, hóa đơn hiện tại) | 1 / 5 s | 2 | như trên |
| energy → account | GET `/internal/users/{id}/membership?home_id=` (mức chi tiết của thành viên, cho theo dõi: watches.py:107,156,240; plans.py:314 là tra cứu chủ nhà; cũng dùng cho SSE ở dashboard.py:79) | 0,5 / 2 s, cache 30 s | 2 | **đóng khi lỗi**: coi là `daily` |
| copilot → energy | POST `/internal/tools/{name}` kèm `Idempotency-Key` (15 công cụ đọc/ghi dữ liệu) | 1 / 30 s | 1, được phép nhờ khóa | kết quả công cụ báo lỗi, chat vẫn trả lời |
| copilot → text2sql | POST `/api/v1/text2sql/chat/stream` kèm claim ký (`home_id`, `detail`) và `X-Service-Key` | 1 / 120 s giữa hai gói (tools.py:828) | 0 | kết quả công cụ báo lỗi |
| text2sql → energy | GET `/internal/export/{dataset}?since=` và `/internal/export/erased?since=` | 1 / 30 s | 0 (`analytics_sync.py:146`) | worker giữ watermark, kéo lại lượt sau; vẫn trả lời bằng bản đã có |
| account → energy, copilot, notification | POST `/internal/users/{id}/erase` (energy: `/internal/energy/users/{id}/erase`) kèm `Idempotency-Key = <saga_id>:<service>`, body `{home_id?, owner_alone}` (energy không biết thành viên nên account báo); energy trả **202** và chạy xóa như tác vụ nền idempotent (xóa số đo cả năm không xong trong 10 s; lần gọi lại thấy trạng thái đang chạy) | 0,5 / 10 s | 2 | saga giữ trạng thái chờ, hỏi lại đến khi `done` |
| account → energy | GET `/internal/homes/{id}` (hồ sơ nhà + `ai_detail`; dùng cho khách demo, `POST /demo/homes/{key}/view` và copilot) | 0,5 / 2 s | 2 | 404 giữ nguyên, 503/504 báo lại |
| account → energy, copilot, notification | GET `/internal/outbound?user_id=` (ghép cho GET `/users/me/outbound`) | 0,5 / 2 s | 1 | trả phần có được kèm danh sách service vắng |
| account → Keycloak | xóa/tạo người dùng | 10 s | vòng thử lại backoff 1 phút đến 1 giờ | saga ở `IDENTITY_DELETING` |
| copilot → OpenRouter, energy → OpenWeather | giữ nguyên (20 s, 5 s) | | | như hôm nay |

Bộ đếm đang nằm trong bộ nhớ (khách demo, thử mã mời, giọng nói: demo.py:50-67, members.py:32-34, copilot.py:131-149) giữ nguyên khi mỗi service một bản; đường lên nhiều bản ở mục 9.

## 5. Sự kiện (RabbitMQ)

Một exchange `wattprint.events` (topic, bền). Mỗi consumer có queue riêng kiểu **quorum**, `x-delivery-limit: 5`, `x-dead-letter-exchange: wattprint.dlx` → `<queue>.dlq`. Bên phát ghi `tb_outbox` **cùng giao dịch** với thay đổi nghiệp vụ; một vòng nền (`FOR UPDATE SKIP LOCKED`) phát với publisher confirm rồi đánh dấu đã gửi. Bên nhận ghi `(consumer, event_id)` vào `tb_processed_message` **cùng giao dịch** với tác dụng; trùng thì bỏ qua. Lỗi tạm: `reject(requeue=True)`, sau 5 lần giao lại (tức 6 lần giao tất cả) broker chuyển vào DLQ. Đã đo trên RabbitMQ 4.4.1: `nack(requeue=True)` không được tính vào `x-delivery-limit` nên tin lặp mãi và không bao giờ vào DLQ; `reject` không requeue sẽ vào DLQ ngay.

| Khóa định tuyến | Bên phát | Nội dung chính | Bên nhận | Tác dụng |
|---|---|---|---|---|
| `energy.alert.opened` | energy (insight, cùng giao dịch ghi tb_alert) | event_id, alert_id, home_id, kind, severity, ts, device_name, payload, dedup_key, watch_owner_id | notification (`notification.alerts`) | tạo **một** hàng chờ theo nhà (mục 7.1); người nhận được xác định ở pha 2. Chỉ phát khi alert **lần đầu đủ điều kiện gửi** (`warning`/`critical` hoặc `tier_near`), dùng cột `notified_at` có sẵn làm dấu đã phát: alert vào `info` rồi lên `warning` ở lượt sau vẫn phát đúng một lần (`detectors.py:297,337-345` ghi đè `severity` bằng upsert). Test: info → warning → một sự kiện. |
| `energy.nilm.lagging` | energy (job hằng ngày) | danh sách home_id, độ trễ | notification | Telegram cho người vận hành |
| `copilot.feedback.negative` | copilot | message_id, share_content; nội dung chỉ khi share_content là true | notification | Telegram cho người vận hành |
| `account.member.removed` / `account.member.changed` | account | home_id, user_id, mức chi tiết mới | energy, copilot | xóa theo dõi, kế hoạch (energy) và hội thoại (copilot) của người đó; hạ về daily xóa phần mịn (members.py:134-150 hôm nay) |
| `account.guest.expired` | account (quét khách) | user_id | energy, copilot, notification | gọi cùng hàm `erase` |

**Ba điều cố ý không đi qua broker** (mỗi điều có cơ chế khớp hơn trong mã): số đo (không có nhà thật gửi; replay ghi trực tiếp; khối lượng ~105k dòng/nhà/ngày không phải việc của broker); SSE của dashboard (poll DB 3 s, `dashboard.py:76,96`, có `shortcut:` LISTEN/NOTIFY); dữ liệu cho text2sql (kéo theo watermark, mục 7.5). **Khi quyền truy cập bị cắt:** account cắt **ngay trong yêu cầu** (authz thôi trả quyền); chỉ phần dọn dữ liệu cá nhân là bất đồng bộ, hoàn tất trong vài giây khi các bên sống, và không mất khi một bên tắt.

## 6. Gateway

Envoy là điểm vào duy nhất (cổng công bố 21093, web và Expo đặt `API_BASE_URL` tới đó). Web là BFF (trình duyệt gọi route của Next, máy chủ Next gọi API: `lib/http.ts:51-70`), Expo gọi thẳng API (`src/env.ts:10`): gateway đứng trước **API**, không đối diện trình duyệt.

| Việc | Cách |
|---|---|
| Kiểm JWT (RS256, `iss`, `aud`, JWKS Keycloak) | `jwt_authn` (**dời** chỗ kiểm từ `auth/services/token.py:9`, không thêm chỗ thứ hai; `azp ∈ KEYCLOAK_CLIENT_IDS` và `typ=Bearer` của `.claude/rules/auth.md` Envoy không kiểm được, nên `/internal/authz` kiểm hai điều này); cấu hình issuer/JWKS tách đôi cho compose (`config.py:15-22`) chuyển về Envoy |
| Quyền theo nhà | `ext_authz` → account `GET /internal/authz`; trả `X-Account-Id`, `X-Home-Id`, `X-Home-Role`, `X-Home-Detail`, `X-Home-Demo`, `X-Home-Owner`, `X-Consents`, `X-User-Roles` (giá trị `none` khi rỗng; Envoy **ghi đè** mọi header cùng tên client gửi). Service dựng lại `Membership*` từ header trong `home/dependencies.py` (một chỗ phục vụ 28+6+3+6 route) sau cờ `TRUST_GATEWAY_HEADERS` |
| Route công khai | `/api/v1/health`, GET `/demo/homes`, POST `/demo/homes/{key}/guest`, GET `/homes/provinces`: không `requires`, `ExtAuthzPerRoute{disabled:true}` |
| Đăng nhập lần đầu | `/internal/authz` nhận cả `authorization` vì lần đầu phải tạo dòng `tb_users` (`auth/services/user.py:11-43`): GET có ghi |
| Định tuyến (thứ tự khớp) | `/users/me/preferences` → notification; `/notifications` → notification; `/users`, `/demo`, `/homes/invites`, `/homes/current/{invites,members,membership}` → account; `/copilot` → copilot; **còn lại → energy**; `/internal/*` → 404 |
| Timeout theo route | 2 s health, 5 s đọc nhẹ, 15 s mặc định, 30 s `/copilot`; SSE: không timeout tổng, `idle_timeout` 300 s (energy stream, tối đa 10 phút ở `dashboard.py:21`) và 150 s (chat: 4 vòng công cụ + 120 s của text2sql) |
| Thử lại | chỉ GET, 1 lần ở Envoy; thử lại giữa service do `http.py` lo; không để hai tầng cùng thử (tối đa 9 lần) |
| Breaker, bulkhead | **Bulkhead**: `circuit_breakers` của Envoy (giới hạn đồng thời, hàng chờ). **Breaker**: ở `libs/wattprint_common/wattprint_common/http.py` cho từng đích gọi. Không dùng `outlier_detection` của Envoy: mỗi cluster chỉ một host nên Envoy vào chế độ panic và vẫn gửi tới host đã bị đẩy ra, còn nếu ép tắt panic thì năm lỗi 503 liên tiếp (ví dụ `demo_full` ở route công khai) cắt cả API 30 s |
| Giới hạn tốc độ | `local_ratelimit` chỉ là **trần tải tổng**. Không đặt hạn mức theo IP: web đi qua BFF nên mọi yêu cầu mang IP máy chủ Next, Expo chỉ gọi `/users/me` (`profile/api.ts:6`). Hạn mức theo người giữ ở service vì cần danh tính và DB: 20 tin/phút ở copilot (`conversations.py:14`), giọng nói, khách demo (`demo.py:44-67`, IP người xem đi trong `X-Demo-Visitor` do máy chủ Next gửi kèm `x-demo-secret`) |
| Mã yêu cầu | Envoy sinh `X-Request-Id` (hôm nay chưa có); service ghi log và chuyển tiếp; uvicorn `--proxy-headers` |

**Chi phí thật:** `ext_authz` là một lời gọi thêm cho mọi yêu cầu có đăng nhập, và account chết thì mọi route đó trả 503 (route công khai và `/health` vẫn sống). Đây là **fail-closed có chủ ý**: `failure_mode_allow: false`, `status_on_error: ServiceUnavailable` (`envoy.yaml:82-84`); cho request đi tiếp khi account chết nghĩa là bỏ qua kiểm quyền theo nhà. Filter `ext_authz` của Envoy không có cache quyết định (chỉ `clear_route_cache`), nên "cache ngắn cho authz" ở mục 9 phải tự viết trong account. Đây là chi phí của việc gom quyền theo nhà vào một chỗ; nó được đo như một kịch bản lỗi (M7), không giấu. Hành vi đổi: hôm nay Keycloak chết thì API trả 503 (K3); sau gateway, JWKS không tải được lúc cache nguội thì `jwt_authn` trả 401.

## 7. Các luồng chính

### 7.1 Cảnh báo → thông báo (thay job mail 60 s)

![Luồng cảnh báo: energy phát sự kiện, notification tạo hàng gửi, vòng gửi gọi SMTP ngoài giao dịch](../diagrams/target-alert-flow.svg)

*Hình 3. Hai pha: nhận sự kiện (nhanh, trong giao dịch) và gửi (chậm, ngoài giao dịch).*

1. **Energy phát.** `insight` ghi `tb_alert` và `tb_outbox` trong một giao dịch (hôm nay: `detectors.py:324-347` và `watches.py:431-462`). Bộ lọc giữ như cũ: alert `open`, kind `tier_near` hoặc mức `warning`/`critical` (`mail.py:206-213`), **và còn mới trong 1 ngày** (`mail.py:20,222`: không gửi thư trễ; áp ở pha 2 để hàng tồn sau sự cố dài bị bỏ thay vì gửi cũ).
2. **Nhận sự kiện (pha 1, không gọi account).** Consumer **chỉ** ghi, trong một giao dịch, inbox và một hàng `tb_notification` (`status=PENDING`, `target=home:<id>`, `ref = home:dedup_key:ngày ICT` như `mail.py:232`; `INSERT … ON CONFLICT DO NOTHING`, khóa duy nhất `(target, kind, ref)`) rồi ack. Không còn lời gọi nào có thể lỗi tạm thời ở pha này, nên requeue-và-DLQ chỉ còn dành cho tin hỏng thật (6 lần giao rồi DLQ, `events.py:229-262`; phát lại DLQ bằng `scripts/replay_dlq.py`, xem thử bằng `scripts/demo_dlq.py`).
3. **Gửi (pha 2).** Vòng gửi nhận hàng `PENDING` đến hạn bằng `SKIP LOCKED`. Với hàng theo nhà, gọi account `recipients` (email, vai trò, mức chi tiết, đồng ý `email`, đang hoạt động) **ngay lúc gửi** (nên đồng ý bị rút giữa chừng thì không gửi) và **kiểm lại alert còn `open`** (`mail.py:210`; alert đã đóng trong lúc chờ thì bỏ) rồi áp quy tắc cũ: loại `viewer` (`mail.py:177`); theo dõi chỉ báo cho chủ theo dõi; `tier_near` theo `notify_tier`; còn lại theo `notify_anomaly`; mức `daily` nhận bản chung không nêu giờ/công suất/thiết bị. Mỗi người nhận thành một hàng con duy nhất `(user_id, kind, ref)`. Account lỗi → hẹn lại, **không tính vào `attempts`**. Mỗi hàng con: đặt `SENDING` kèm `lease_token` và hạn thuê **60 s** (lớn hơn timeout SMTP 20 s), **commit rồi mới gọi SMTP**, ghi sổ outbound trước khi gửi, rồi đặt `SENT` chỉ khi `WHERE lease_token = …` còn khớp. Lỗi SMTP hoặc hết hạn thuê đều tăng `attempts`, hẹn lại 1, 5, 30 phút, quá 5 lần là `DEAD` (người dùng thấy qua `GET /notifications`; hàng của người vận hành thấy qua log và chỉ số `notification_dead_total`). Khe hở trùng duy nhất còn lại là chết đúng giữa lúc SMTP vừa xong và chưa ghi `SENT`, hẹp hơn hôm nay (`mail.py:247-259`).
4. **Thư tuần** (thứ Hai từ 8h ICT, `mail.py:302-331`): bộ lập lịch của notification liệt kê người có `weekly_summary`, hỏi account (`recipient`: email, hoạt động, vai trò ≠ viewer, đồng ý `email`) và energy (`weekly-summary`: tên nhà, kWh tuần từ `reading_1d`, hóa đơn hiện tại), ghi hàng với `ref = YYYY-Www:home`, rồi cùng vòng gửi. Hàng gửi được thử lại theo backoff, không phụ thuộc vào việc xong trong cùng giờ.
5. **Telegram** (phản hồi xấu, NILM lag) đi cùng đường: hàng `channel=telegram`, người nhận là người vận hành, nội dung câu hỏi/câu trả lời chỉ có khi `share_content` là true.

### 7.2 Xóa tài khoản (saga, người dùng đang chờ 204)

Hôm nay: một giao dịch xóa dữ liệu, commit (`account.py:63`), rồi mới gọi Keycloak (`:65-73`); Keycloak từ chối thì người gọi nhận 503 nhưng dữ liệu đã mất, và lần đăng nhập sau tạo lại hồ sơ rỗng (`user.py:31-35`). Account điều phối **bằng HTTP đồng bộ**, trạng thái ở `tb_deletion_saga`:

| Bước | Việc | Hoàn tác được? |
|---|---|---|
| 0 | còn thành viên khác → 409 `home_has_members`; đã có saga mở → 409 `account_deleting` | không cần |
| 1 | account: `is_active=false` (authz trả 403), thu hồi lời mời chưa dùng (nhận mời trả 409 `home_closing`), ghi saga `REQUESTED` | **có**: bật lại, mở lại lời mời |
| 2 | account → energy `erase` (theo dõi, kế hoạch, phản hồi cảnh báo của người đó; nếu là chủ nhà không còn thành viên thì thêm số đo và nhà; ghi `tb_erased_home`) → `ENERGY_ERASED` | không (dữ liệu đã mất). Chỉ hoàn tác bước 1 khi energy trả **4xx rõ ràng**; 503/504 thì thử lại (có thể energy đã commit), kể cả khi dò thấy nhà còn nguyên |
| 3 | account → copilot `erase` (hội thoại, nhật ký gửi ra ngoài) → `COPILOT_ERASED` | không: thử lại, lỗi mãi thì báo người vận hành |
| 4 | account → notification `erase` (tùy chọn, hàng gửi, sổ) → `NOTIFICATION_ERASED` | như trên |
| 5 | account → Keycloak xóa (204 hoặc 404 đều thành công), backoff 1 phút đến 1 giờ → `IDENTITY_DELETED` | không: thử lại |
| 6 | account xóa thành viên, đồng ý, người dùng → `DONE` | |

`DELETE /users/me` chờ tối đa 8 s: xong thì 204 (web không đổi), chưa xong thì 202 kèm `saga_id`; tác vụ quét mỗi 60 s gửi lại cho saga treo quá 2 phút (hai mốc đặt bằng biến môi trường để demo rút ngắn). Mọi `erase` idempotent nhờ `Idempotency-Key = <saga_id>:<service>`. **Web cần chấp nhận 202** (`features/auth/server.ts:23-25` hôm nay chờ 204): việc nhỏ ở repo web, chưa kiểm cách xử lý.

### 7.3 Tạo khách demo (trạng thái chờ giữa account và Keycloak)

Hôm nay (`demo.py:228-260`): `kc.delete` thất bại chỉ ghi log (`:183-189`); `_purge` chỉ quét `tb_users` (`:209-225`) nên tài khoản Keycloak không có dòng người dùng không bao giờ bị dọn; `kc.delete` ném lỗi trong `except` thay lỗi gốc (`:255-259`). Đích: `tb_guest_provision` (`username` định trước như `demo.py:237`, `sub` điền khi biết, `state`, `expires_at`). Keycloak tự cấp `sub` (`demo.py:181`), nên khóa ghi trước là username.

| Bước | Việc | Hoàn tác |
|---|---|---|
| 0 | account kiểm cục bộ nhà demo còn (chủ toml nối `tb_users` và `tb_home_member`, `demo.py:70-97`); không thì 404 ngay | không có tác dụng phụ |
| 1 | ghi `PROVISIONING` kèm username **trước** khi gọi Keycloak | xóa dòng |
| 2 | Keycloak tạo người dùng | xóa theo username |
| 3 | account tạo `tb_users`, `tb_home_member` | xóa hai dòng |
| 4 | `ACTIVE` | |

Lỗi ở bước 2-3: hoàn tác ngược. Hoàn tác thất bại (Keycloak không trả lời): `ORPHAN`, vòng quét xóa theo username (`GET /users?username=…&exact=true`; 404 là thành công). Khách hết hạn: quét chuyển `EXPIRING`, phát `account.guest.expired`, xóa Keycloak, xóa dòng. Luồng này nằm giữa account và Keycloak; luồng nhiều service bắt buộc của đề là xóa tài khoản (7.2).

### 7.4 Ghi từ lượt chat

Công cụ tạo theo dõi và kế hoạch chạy trong vòng chat (`chat.py:396`) và commit ở đầu vòng sau (`:360`); lỗi LLM hoặc đứt kết nối sau đó để lại bản ghi mà câu trả lời không lưu (`:431-436`, `:297`). Khi công cụ chuyển sang energy, mỗi lời gọi ghi mang `Idempotency-Key = <reply_id>:<vòng>:<chỉ số>` (chỉ số riêng lẻ `i` ở `chat.py:394` bắt đầu lại mỗi vòng nên sẽ trùng); energy lưu khóa ở `tb_idempotency` và trả kết quả cũ khi trùng. `cancel_watch` vào `WRITES` (hôm nay người xem demo hủy được theo dõi, `tools.py:1295`). Chưa kiểm: `create_watch` có chống trùng sẵn không.

### 7.5 Text2SQL và bản đọc riêng

Text2SQL sinh SQL tự do nên cần bảng để truy vấn và không được trỏ vào DB của energy (hôm nay đặt `app.copilot_token` rồi đọc view `copilot_ro` trên DB chính: `source_query_repository.py:84-85`). Đích:

- **Kéo, không đẩy.** Energy công bố `GET /internal/export/{dataset}?since=` (phân trang, ổn định theo khóa) cho: home, device, series, reading_1h, reading_1d, bill, bill_item, alert, suggestion, forecast_snapshot, ước tính thiết bị 1h/1d. Worker nạp của text2sql (hàng đợi Postgres, `worker.py:60-90`) kéo theo lịch và upsert vào schema `analytics` trong text2sql-db. Không dùng RabbitMQ vì khối lượng và vì text2sql đã có lịch và thử lại.
- **Đúng dữ liệu.** (a) *Kéo lại cửa sổ làm mới*: `reading_1h` và `device_estimate_1h` tính lại trong 30 ngày, `reading_1d` và `device_estimate_1d` trong 60 ngày (`design.md:111`), hóa đơn làm mới hằng giờ tại chỗ (`jobs.py:44-57`, `worker.py:30`): mỗi tập có `lookback` bằng cửa sổ của nó (bill: kỳ hiện tại và kỳ trước, **chưa kiểm mã billing**), watermark tính từ `now - lookback`, upsert theo khóa. (b) *Tập xóa*: energy ghi `tb_erased_home` trong `erase`, `GET /internal/export/erased?since=` trả danh sách `(home_id, before)` (`before` rỗng = cả nhà; có giá trị = `DELETE /homes/current/history`, `home/services/home.py:93-112`); text2sql xóa `analytics` của nhà đó tương ứng. Dữ liệu hết hạn theo retention (`design.md:113-120`) áp cùng thời hạn bằng cấu hình dùng chung.
- **Lọc theo nhà và mức chi tiết.** Độ chi tiết gắn với phiên, không gắn với nhà (`tools.py:813` ghi `ScopeToken(home_id, detail)`; `watches.py:103-115` hạ về `daily`; `current_detail()` chặn view `_1h`). Copilot gửi **claim ký** (HMAC bằng khóa dịch vụ) mang `home_id` và `detail`; text2sql kiểm chữ ký và `exp` (≤ 5 phút), ghi **một dòng token mờ** (home, detail, hạn) vào text2sql-db rồi đặt GUC chỉ chứa id token; các view `security_barrier` nối với bảng token và trả 0 dòng khi thiếu. (Đặt thẳng `app.home_id`/`app.detail` làm GUC là sai: SQL do LLM sinh có thể gọi `set_config` và tự nâng quyền; token mờ giữ đúng cách của `tools.py:813` hôm nay.) SQL sinh ra chỉ chạy trên các view `security_barrier` trong `analytics`, chặn view giờ khi `detail = daily` (cùng quy tắc `.claude/rules/copilot.md`). Truy vấn dùng role chỉ đọc `analytics_ro` gắn cứng trong compose (hôm đó text2sql không ép vai trò, README:55).
- **Đường tạm** từ M4 đến M6: text2sql vẫn đọc `copilot_ro` trong energy-db; copilot xin token qua `POST energy /internal/tools/query_data/scope`. Trong khoảng này **chưa được nói** "không service nào chạm DB của service khác".
- Chỉ xuất bảng tổng hợp giờ/ngày, không xuất số đo thô; text2sql trễ theo chu kỳ kéo (vài phút); energy sập thì text2sql vẫn trả lời từ bản đã có.

## 8. Quyền riêng tư và an toàn

- Chỉ Envoy mở cổng ra ngoài; `/internal/*` chỉ trong mạng compose; service chỉ tin `X-Home-*` khi `TRUST_GATEWAY_HEADERS` bật và yêu cầu đến từ Envoy.
- **Bốn khóa theo vai trò** (không có khóa theo từng cặp service; mọi khóa nằm chung một `.env`, tách thêm không giảm rủi ro mà tăng số biến phải điền):

  | Khóa | Ai gửi → ai kiểm | Nơi trong code |
  |---|---|---|
  | `GATEWAY_KEY` | Envoy thêm vào mỗi request chuyển tiếp (`x-gateway-key`) → service chỉ tin `X-Home-*` khi khớp | `envoy.yaml:116`, `libs/.../identity.py:37-40`, `core/app/config.py:95` |
  | `INTERNAL_SERVICE_KEY` | service → `/internal/*` của service khác, và Envoy → `/internal/authz` (`X-Service-Key`) | `envoy.yaml:89`, `identity.py:72-73`, `account/.../clients.py:21`, `notification/.../clients.py:20`, `copilot/.../tool_client.py:32` |
  | `TEXT2SQL_SERVICE_KEY` | copilot và energy → text2sql (`X-Service-Key`), cũng là khóa ký claim phạm vi | `text2sql_service/dependencies.py:11-26`, `copilot/.../tools.py:148-152`, `core/.../tools/services/tools.py:771-776` |
  | `TEXT2SQL_EXPORT_KEY` | text2sql worker → `/internal/export` của energy | `core/.../tools/routes/export.py:19`, `analytics_sync.py:152` |

  Sai hoặc thiếu khóa thì 401 (giữ nguyên hợp đồng).
- **Đồng ý** (`tb_consent` ở account): mỗi service gửi dữ liệu ra ngoài kiểm trước khi gửi (copilot kiểm `wappi` ở route, `copilot.py:54`, qua `X-Consents`; notification kiểm `email` qua `recipients` **lúc gửi**, vì đồng ý có thể đổi giữa sự kiện và lúc gửi). `CONSENT_ENFORCED` hôm nay mặc định tắt (`config.py:87`): bật trong compose và trong bộ test của đề.
- **Mức chi tiết** (`daily`/`hourly`) giữ: header `X-Home-Detail` cho route, claim ký cho text2sql, `recipients` cho thông báo; lỗi liên lạc với account thì **đóng** (coi là `daily`).
- **Sổ gửi ra ngoài**: mỗi service gửi ra ngoài (copilot→LLM, notification→SMTP/Telegram, energy→OpenWeather) giữ `tb_outbound_log` riêng, ghi **trước** khi gửi trong session riêng (như `outbound.py:105-133`); `GET /users/me/outbound` do account ghép từ các service, thiếu service nào thì trả phần có được kèm danh sách vắng. Giữ 90 ngày (`outbound.py:152-160`).
- **Xóa**: `erase` ở energy, copilot, notification; text2sql xóa theo `tb_erased_home`; thành viên rời nhà và khách hết hạn đi qua sự kiện (mục 5).

## 9. Vận hành và đường lên nhiều bản (HA)

**Compose (một lệnh `docker compose up`):** db (của energy), account-db, copilot-db, notification-db, text2sql-db, qdrant, keycloak-db, keycloak, rabbitmq, envoy, mailpit; service: account, api, insight, nilm, replay, copilot, notification, text2sql, text2sql-worker (22 service trong `docker-compose.yml`, gồm hai container chạy một lần `seed` và `analytics-setup`; bản server `docker-compose.prod.yml` đưa `db` ra ngoài và tắt `mailpit` bằng profile, xem [deploy.md](../deploy.md)). Mỗi service có Dockerfile riêng **chỉ copy `libs/` và mã của mình** (ảnh nào cũng chứa toàn bộ mã thì "mã riêng" không đứng được); riêng **thư viện bên thứ ba dùng chung một `uv.lock`** (`pyproject.toml` ở gốc), nên ảnh lớn hơn mức cần (lightgbm, pandas có trong mọi ảnh). Chưa tách bằng `uv sync --package`: uv workspace cũng chỉ có một lockfile, và nhóm `nilm` với `text2sql` xung đột phiên bản numpy nên đã khai `conflicts`. Mỗi service có `GET /health` (503 khi mất DB của nó); compose thêm healthcheck cho mọi service và `depends_on: service_healthy` (lúc thiết kế api không có healthcheck, insight/nilm chỉ chờ `service_started`). Mỗi service migrate DB của mình lúc khởi động: `CMD` của Dockerfile chạy `alembic upgrade head && exec uvicorn` (`services/core/Dockerfile:26`, và `account`, `copilot`, `notification`, `text2sql`). `insight`, `nilm`, `replay`, `text2sql-worker` ghi đè `command` nên không migrate; vì vậy mỗi database chỉ có một container migrate và không tranh nhau.

**Quan sát:** `X-Request-Id` xuyên suốt, log dạng dòng có request id; giao diện quản trị RabbitMQ cho DLQ; B4 đạt bằng CI chạy pytest và newman (mốc M0, M7).

**Đường lên nhiều bản** (không làm trong đề, nhưng thiết kế không chặn). Mỗi mục là một chỗ hôm nay dựa vào "chỉ một bản":

| Trạng thái hôm nay | Hỏng khi ≥2 bản | Hướng sửa |
|---|---|---|
| bộ đếm khách demo, mã mời, giọng nói (trong bộ nhớ) | hạn mức nhân N | đếm trong DB của service (chat đã làm vậy, `conversations.py:14`) |
| job insight chạy theo `next_at` của từng bản (`insight/worker.py:21-26,61-68`) | mỗi bản chạy mọi job (khóa advisory chỉ chặn chồng lấn) | bảng `tb_job_run` cấp lượt bằng `SKIP LOCKED` |
| vòng outbox, quét saga, bộ lập lịch thư tuần | phát/quét trùng | `SKIP LOCKED` + khóa duy nhất (đã nằm trong thiết kế) |
| mọi bản chạy `alembic upgrade head` lúc khởi động | tranh nhau migrate | job `migrate` chạy một lần, service chờ `service_completed_successfully` |
| `local_ratelimit` của Envoy đếm theo instance | giới hạn nhân N | dịch vụ giới hạn toàn cục (Redis) |
| cache dự báo, thời tiết, bundle NILM trong process | tính lại/tốn RAM nhân N | chấp nhận, hoặc cache dùng chung |
| RabbitMQ một node | node chết là mất kênh | cụm 3 node, quorum queue nhân bản 3, publisher confirm, `pause_minority` |
| Postgres, Keycloak, account một bản | account chết là mọi route đăng nhập 503 | replica + failover; ≥2 bản account; cache ngắn cho authz |

Khi số nhà lên hàng nghìn, luồng số đo → NILM hợp một log kiểu Kafka hơn (giữ lại, phát lại, chia theo nhà); với vài nhà và độ trễ 60-300 s, poll DB là đúng.

## 10. Lộ trình triển khai

Cỡ: S dưới nửa ngày, M một đến hai ngày, L ba ngày trở lên (một người, gồm sửa test). **Tổng khoảng 43 người-ngày**, sai số ±30% (chưa đo lại từng việc; M5 và M6 phụ thuộc điều chưa kiểm ở mục 12). Đường găng khoảng 31 ngày (M0 → M1 → M2 → M3 hoặc M4 → M5 → M7); với ba người làm song song M3, M4, M6 thì khoảng 3-4 tuần. Chuẩn xuất phát: 1070 test xanh, newman 14/14, `module boundaries ok`. Sau **mỗi** bước chạy đủ bộ test; không gộp bước.

![Phụ thuộc giữa các mốc](../diagrams/target-milestones.svg)

*Hình 4. M3 và M4 chạy song song sau M2 rồi gộp ở M5; M6.1 chạy sớm sau M1, 6.2 chờ M4.3, 6.4 chờ M5.*

| Mốc | Việc chính | Cỡ | Phụ thuộc | Đạt (đề) |
|---|---|---|---|---|
| M0 Nền và lưới an toàn | 0.1 baseline pytest trong Docker; 0.2 bộ kiểm sở hữu dữ liệu; 0.3 sửa lỗi tìm thấy; 0.4 CI chạy pytest | 3 ngày | không | B4 (một phần) |
| M1 Cổng vào | 1.1 danh tính từ header; 1.2 Envoy; 1.3 `http.py` và `/health`; 1.4 request id | 4 ngày | M0 | M4, B2, B3, M5 (một phần) |
| M2 Thông báo và RabbitMQ | 2.1 thư viện sự kiện; 2.2 service notification; 2.3 bên phát; 2.4 route nội bộ của account/energy | 6 ngày | M1 | B1, nửa M2 |
| M3 Account và saga | 3.1 tách `membership`; 3.2 `erase`; 3.3 saga xóa tài khoản; 3.4 khách demo; 3.5 gỡ SQL chéo | 7 ngày | M1, M2.1, M2.2 (erase của notification) | M6, M2 |
| M4 Copilot | 4.1 API công cụ của energy; 4.2 tách copilot; 4.3 claim ký và đường tạm | 6 ngày | M1, M2.1 | M2 |
| M5 Tách database | 5.1 alembic riêng; 5.2 chép dữ liệu; 5.3 bỏ 15 FK; 5.4 compose, role, seed; 5.5 test | 6 ngày | M3, M4 | M2, M7 |
| M6 Text2SQL | 6.1 export của energy; 6.2 bản đọc ở text2sql; 6.3 test hợp đồng; 6.4 cắt đường tạm | 6 ngày | M1 (6.1); M4.3 (6.2, claim ký); M5 (6.4) | hoàn tất "không chạm DB" |
| M7 Kiểm thử và đo lỗi | 7.1 OpenAPI + 4xx; 7.2 Postman; 7.3 kịch bản lỗi trước/sau; 7.4 đồng bộ tài liệu | 5 ngày | M5 (kịch bản text2sql cần thêm M6) | M3, M8 |

### M0. Nền và lưới an toàn (3 ngày)
- **0.1** Chạy đủ `pytest` trong Docker, ghi số đạt, số bỏ qua, thời gian vào `docs/work/<ngày>-soa-m0/baseline.md`. Test: bộ chạy xanh như AGENTS.md.
- **0.2** `scripts/check_ownership.py`: bản đồ bảng → service (`SERVICE_TABLES`) và mô-đun → service; kiểm FK trong ORM, `select(Model)` của mô-đun khác (hai chỗ ở mục 3), tên bảng trong SQL thô và import; baseline đo bằng chính script theo bản đồ sở hữu đích (dự kiến **12 FK, 14 SQL, 28 import** chéo); CI fail nếu tăng, mục tiêu về 0 ở M5. Hôm nay `check_boundaries.py` chỉ quét `app/` và đường import (không thấy FK và SQL thô). Test: `tests/test_check_ownership.py` trên cây mẫu nhỏ.
- **0.3** Sửa ba lỗi không cần chờ tách: `cancel_watch` vào `WRITES` (`tools.py:1295`; test người xem demo hủy bị chặn); healthcheck cho api và `depends_on: service_healthy` cho insight, nilm (`docker-compose.yml:193-197,216-220`); Telegram ghi sổ outbound và kiểm đồng ý như đường thư (nội dung đã chỉ gửi khi `share_content`, `copilot.py:119`).
- **0.4** CI thêm job pytest với service container TimescaleDB (`ci.yml` hôm nay chỉ ruff và ranh giới, `:20-22`): để mọi mốc sau có lưới an toàn.

### M1. Cổng vào (4 ngày)
- **1.1** `libs/wattprint_common/wattprint_common/identity.py`: dựng `Membership*` từ header sau `TRUST_GATEWAY_HEADERS`; `GET /internal/authz` trong mô-đun auth (đọc `tb_home_member`, người dùng hoạt động, đồng ý, cờ demo, chủ nhà; tạo hồ sơ lần đầu). Đổi **một chỗ** `home/dependencies.py`. Test: header giả không có tác dụng; 56 route trả đúng 401/403/200 như trước.
- **1.2** `envoy/envoy.yaml` + compose: `jwt_authn`, `ext_authz`, bảng định tuyến (mục 6), timeout, SSE, route công khai; đóng cổng 11093 của api; cập nhật `.claude/rules/auth.md` (JWKS chết → 401 ở gateway, không còn 503 ở FastAPI). Test: không token 401; sửa 1 ký tự 401; `X-Home-Id` giả bị ghi đè; newman 14/14 qua gateway; SSE chat chạy qua.
- **1.3** `libs/wattprint_common/wattprint_common/http.py` (timeout, thử lại, 503/504, breaker, bulkhead, `Idempotency-Key`, chuyển `X-Request-Id`); `/health` cho mọi tiến trình. Test: bảng mô phỏng lỗi nối/quá hạn/4xx cho đúng 503/504/giữ 4xx.
- **1.4** `--proxy-headers`, log có request id.
- **Dừng ở đây được gì:** gateway, JWT, breaker/bulkhead, health, timeout; **chưa** đạt "3 service".

### M2. Thông báo và RabbitMQ (6 ngày)
- **2.1** `libs/wattprint_common/wattprint_common/events.py`: khai báo exchange, queue quorum, DLX, `x-delivery-limit`; vòng outbox (confirms, `SKIP LOCKED`); consumer có inbox `tb_processed_message`; RabbitMQ vào compose. Test: phát hai lần → một tác dụng; tin hỏng → 6 lần giao (giới hạn 5 lần giao lại) rồi vào DLQ, và có lệnh phát lại DLQ (`scripts/replay_dlq.py`); tắt broker → outbox giữ, bật lại phát bù.
- **2.2** (tạm thời, đến M3.3: `DELETE /users/me` gọi thêm erase của notification để tùy chọn và hàng gửi không mồ côi) Mô-đun `notification` + `notification-db` (`tb_preference`, `tb_notification`, `tb_outbound_log`, `tb_processed_message`); chuyển `UserPreference` và `tb_notification_log` (sao chép, kiểm số dòng); client SMTP/Telegram và mẫu (`alert_text`, `weekly_summary`: `mail.py:60-165,274-299`) chuyển sang; 4 route công khai; hàng gửi hai pha (mục 7.1). Test: không gửi trùng, SMTP lỗi → thử lại → DEAD, đồng ý bị rút giữa chừng → không gửi, người nhận `daily` nhận bản chung, theo dõi chỉ báo chủ.
- **2.3** Bên phát: `insight` ghi `tb_outbox` cùng giao dịch với `tb_alert`; NILM lag; phản hồi xấu của copilot; xóa job `mail` khỏi `insight/worker.py`. Test: alert → đúng một thư.
- **2.4** Account: `recipients`, `membership`; energy: `weekly-summary` (thay các SQL thô `mail.py:175,224,265,312`). Test: hợp đồng từng route.
- **Dừng ở đây được gì:** điểm cộng RabbitMQ (+0,5) và một service tách thật, có bằng chứng nghiệp vụ.

### M3. Account và saga (7 ngày)
- **3.1** Tách `home` thành `membership` (thành viên, lời mời; sang account) và hồ sơ nhà (energy); entry `app/services/account/main.py`, `docker/account.Dockerfile`; cụm Envoy. Thay import trễ `members.py:138-150` bằng `account.member.*` (cần 2.1). Test: bộ test thành viên/lời mời xanh trên service account. Consumer `account.member.*` của **energy** (xóa theo dõi, kế hoạch) và của **copilot** (xóa hội thoại; copilot còn trong cùng tiến trình đến M4) đặt ở đây, để lời gọi trực tiếp cũ chỉ bị gỡ khi cả hai consumer đã chạy.
- **3.2** `POST /internal/users/{id}/erase` ở energy, copilot, notification (idempotent). Test: gọi hai lần, kết quả như một.
- **3.3** Saga xóa tài khoản (mục 7.2): `tb_deletion_saga`, tác vụ quét, 204/202; web chấp nhận 202. Test: thành công 204; Keycloak chết → 202 rồi quét hoàn tất; energy trả 4xx → `COMPENSATED`; energy tắt → 202, chờ, bật lại thì hoàn tất; nhận mời khi đang xóa → 409.
- **3.4** Khách demo (mục 7.3): `tb_guest_provision`, `ORPHAN`, quét; `account.guest.expired`. Test: tắt Keycloak khi tạo → `ORPHAN`, bật lại thì dọn.
- **3.5** Gỡ SQL chéo ở `account.py:43-47` và `outbound.py:79,91` (đồng ý qua header/`recipients`), `_is_demo_home` (`home/services/home.py:68-74`) → `X-Home-Demo`.
- **Đạt:** M6 (luồng hoàn tác qua ≥2 service), một nửa M2.

### M4. Copilot (6 ngày)
- **4.1** Energy `POST /internal/tools/{name}` cho 15 công cụ (`tools.py:1140-1290`) với `Idempotency-Key` cho ghi; copilot giữ `search_documents` và vòng LLM. Bước lớn nhất. Test: từng công cụ cho cùng kết quả như hôm nay; công cụ dài mất tiến độ `ctx.report` (chấp nhận, `shortcut:`).
- **4.2** Entry và Dockerfile copilot; `tb_document`/`tb_chunk` (`app/models/knowledge.py`) sang copilot; `tb_suggestion*` và `tb_savings_measure` ở lại energy-db. (Consumer xóa hội thoại đã có từ 3.1.)
- **4.3** (cập nhật `.claude/rules/copilot.md` cùng bước) Claim ký thay `tb_scope_token` phía copilot; đường tạm `query_data/scope` (mục 7.5).
- **Đạt:** service thứ ba tách mã.

### M5. Tách database (6 ngày)
- **Đã làm (2026-12-03):** `docs/work/2026-12-03-soa-m5`. Khác bản đề: bỏ 5 FK thật (không phải 12); chưa tách role trong database mới; script seed và eval dừng khi thiếu URL của service, không rơi về `DATABASE_URL`; bản cũ của bảng account, copilot chưa xóa (`docs/debt.md`).
- **5.1** `alembic/<service>/`: mỗi cây một revision gốc dựng từ lược đồ hiện tại **của riêng service đó**.
- **5.2** `scripts/split_db.py`: chép bảng theo danh sách, đối chiếu số dòng trước khi cắt; chạy trên dữ liệu seed (đã gỡ sau khi cắt).
- **5.3** Bỏ 12 FK (mục 3) cùng kiểm mồ côi; bộ kiểm sở hữu về 0.
- **5.4** Compose: bốn Postgres, role và `DATABASE_URL` riêng, mật khẩu riêng (hôm nay bốn process đăng nhập bằng superuser nên phân quyền không có tác dụng); sửa `scripts/seed_demo_homes.py:130-206` và `seed_demo_plans.py` (ghi account-db và energy-db bằng hai kết nối). Kiểm mart `ai.*` còn ai đọc, bỏ nếu không. Chuyển job `cleanup` xóa `ai.ai_tool_call` (`jobs.py:34`) sang copilot; nếu không, job này lỗi vì thiếu bảng.
- **5.5** Test theo service (`tests/<service>/`, fixture `make_member` ghi `tb_home`, `tb_home_member`, `tb_consent` ở nhiều DB); `tests/db/test_roles.py` thêm ca `svc_*`. Test: service account không kết nối được energy-db; `docker compose up` mọi container healthy.
- **Đạt:** M2 (dữ liệu riêng), M7 (Docker một lệnh).

### M6. Text2SQL (6 ngày)
- **Đã làm (2026-12-03):** `docs/work/2026-12-03-soa-m6`. Khác bản đề ở 7.5: view của bản đọc nằm trong schema `copilot_ro` (bảng nền ở `analytics`) để SQL không phải đổi tên; tám tập nhỏ thay toàn bộ nên bill không cần `lookback`.
- **6.1** Energy: `/internal/export/{dataset}`, `/internal/export/erased`, `tb_erased_home`, `lookback` (mục 7.5).
- **6.2** Text2sql: schema `analytics`, chủ đề kéo trong worker nạp, view `security_barrier` theo `app.home_id`/`app.detail`, role `analytics_ro`, bỏ `SCOPE_TOKEN`, hội thoại theo claim; đăng ký kết nối tự động bằng script.
- **6.3** Test hợp đồng: cột view `analytics` = cột `copilot_ro`; test rò: thành viên `daily` không đọc được giờ; test xóa: nhà bị xóa thì `analytics` sạch; tắt energy → trả lời bằng bản cũ.
- **6.4** Cắt đường tạm (sau M5): bỏ `query_data/scope`.
- **Đạt:** "không service nào chạm DB của service khác" nói được thật.

### M7. Kiểm thử và đo lỗi (5 ngày)
- **7.1** OpenAPI mỗi service, route ném `AppError` khai `responses={4xx: ErrorBody}` (hôm nay chỉ 200/201/204/422).
- **7.2** Postman tách theo service, ≥10 request mỗi bộ gồm lỗi nghiệp vụ; newman trong CI.
- **7.3** Kịch bản lỗi, **đo trước và sau** (trước = các số K của `docs/course/soa/api/fault-results.md`): tắt account (mọi route đăng nhập 503, công khai sống); tắt db-copilot (chỉ copilot lỗi); tắt RabbitMQ (alert vào outbox, thư chậm, bật lại thì đủ và không trùng); tắt notification (queue giữ); SMTP lỗi (DEAD, UI không ảnh hưởng); tắt energy (text2sql vẫn trả lời); Keycloak chết khi xóa (202 rồi hoàn tất).
- **7.4** Cập nhật README, `requirement-map.md`, `docs/system/architecture/README.md` (các chương báo cáo cũ đã xóa). Rule card `.claude/rules/*.md` đổi ngay ở bước làm đổi nó (M1.2, M4.3, M6.2), không dồn về đây.

**Điểm dừng nếu cạn thời gian:** sau M1 chỉ là monolith sau gateway (chưa đạt "3 service"). Đạt đủ bắt buộc cần **M0-M5 và M7**; M2 mang điểm cộng B1; M6 làm cho "dữ liệu riêng" đúng cả với text2sql (trước M6 text2sql còn đọc copilot_ro trên energy-db, và phải nói thẳng như vậy khi bảo vệ).

## 11. Đối chiếu đề bài

| Đề đòi | Phần tử thiết kế | Mốc |
|---|---|---|
| M1 bài toán, ≥5 quy tắc | 9 quy tắc nghiệp vụ hiện có (`requirement-map.md`) | có sẵn |
| M2 ≥3 service, mã và dữ liệu riêng, giải thích | 5 service, 5 DB, mục 1 và 3 giải thích bằng bằng chứng | M3, M4, M5 |
| M3 ≥4 endpoint/service, ≥1 4xx, OpenAPI riêng | account 18, energy 30, copilot 9, notification 4; 4xx ví dụ `already_has_home`, `detail_restricted`, `copilot_rate_limited`, `consent_required` | M7.1 |
| M4 gateway là điểm vào duy nhất | Envoy | M1 |
| M5 timeout, thử lại, 4xx ≠ 503/504, URL từ env, `/health` | `http.py`, bảng mục 4, `/health` mỗi service | M1 |
| M6 luồng ≥2 service có hoàn tác/trạng thái chờ | xóa tài khoản (account, energy, copilot, notification, Keycloak); khách demo (`ORPHAN`) | M3 |
| M7 Dockerfile mỗi service, một lệnh | Dockerfile riêng cho account, energy (dùng chung cho api, insight, nilm, replay), copilot, notification + compose | M5 |
| M8 Postman ≥10, ≥2 lỗi trước/sau | mục 10 M7.2-M7.3 | M7 |
| B1 RabbitMQ, idempotent, DLQ (+0,5) | luồng cảnh báo → thông báo, dọn dữ liệu cá nhân | M2 |
| B2 JWT ở gateway (+0,25) | `jwt_authn` | M1 |
| B3 breaker/bulkhead (+0,25) | breaker và bulkhead trong `http.py` phía service; `circuit_breakers` ở Envoy | M1 |
| B4 CI hoặc log tập trung (+0,25) | CI pytest + newman | M0, M7 |

Báo cáo ≥30 trang, slide ≤10 trang và vấn đáp không thuộc tài liệu này; làm sau khi kiến trúc chạy được.

## 12. Rủi ro và điều chưa kiểm

**Chưa kiểm lúc thiết kế (quyết cỡ hoặc hướng của mốc kèm theo):**

| Điều | Ảnh hưởng | Kiểm ở |
|---|---|---|
| `GET /homes/current/privacy` (`home/routes/home.py:30`) ghi nhận ở energy: có dùng dữ liệu của account không | gán route | M1.1 |
| Ai còn đọc mart `ai.*` | bỏ hay giữ, bỏ đoạn xóa thô | M5.4 |
| `create_watch` có chống trùng sẵn không | độ an toàn thử lại ở M4 | M4.1 |
| Khối lượng kéo lần đầu của dữ liệu replay | cỡ M6 | M6.1 |
| Logic làm mới hóa đơn (lookback của bill) | độ đúng bản đọc | M6.1 |
| Cấu hình SMTP của Keycloak (realm không có trong repo) | hai nơi gửi thư | M2 |
| Dữ liệu seed và mô hình NILM (`dataset/` không có trong checkout) | dựng demo từ bản clone sạch | M0.1 |
| Số liệu khối lượng (`design.md:158,165-166` chép từ doc cũ) | định cỡ | M0.1 |
| `consent_enforced` mặc định (`config.py:87`) ảnh hưởng test hiện có | M2, `consent` tests | M0.1 |

**Rủi ro:**

| Rủi ro | Giảm thiểu |
|---|---|
| Account chết thì mọi route đăng nhập 503 (`ext_authz`) | tra cứu có chỉ mục, ≥2 bản ở HA, đo ở M7.3, nói rõ khi bảo vệ |
| 22 container nặng máy nhóm (`docker compose config --services \| wc -l`) | chưa có profile rút gọn |
| 1074 test được chọn (1070 xanh, 4 bỏ qua) giả định một process, một DB | bộ kiểm sở hữu từ M0; chạy đủ bộ sau mỗi bước; fixture đổi ở M5.5 |
| M4.1 lớn nhất: công cụ dài mất tiến độ từng bước | `shortcut:` truyền NDJSON nếu thấy thiếu |
| Dọn dữ liệu cá nhân thành bất đồng bộ | quyền truy cập cắt ngay; sự kiện không mất nhờ outbox và quorum |
| Hai nguồn thiết kế gateway mâu thuẫn | đã xóa `envoy-gateway-design.md` và các chương báo cáo cũ; mục 6 là bản duy nhất |
