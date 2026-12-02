# Kiến trúc đích và kế hoạch chuyển đổi

Mục tiêu: đưa WattPrint từ một FastAPI theo mô-đun (modular monolith) sang kiến trúc dịch vụ đáp ứng đề bài lớn SOA. Tài liệu này chốt **kiến trúc đích** và **kế hoạch theo mốc**. Chưa có dòng mã nào của kiến trúc đích; mọi con số về hiện trạng kiểm ngày 2026-12-02 ([requirement-map](../course/soa/requirement-map.md), [audit](../work/2026-12-02-docs-rebuild/audit/backend.md)). Bản phân tích đầy đủ của người thiết kế nằm ở [soa-target/design.md](../work/2026-12-02-soa-target/design.md); tài liệu này là bản chốt, đơn giản hơn ở hai chỗ (mục 5).

## 1. Đề bài đòi gì, ta chọn gì

Đề cho tự do ngôn ngữ và cơ sở dữ liệu ("khuyến khích Node.js/Express" chỉ là gợi ý); Envoy, RabbitMQ chỉ là ví dụ. Nhóm 3 người cần **3 service nghiệp vụ** (không tính gateway). Bảo vệ chấm demo một lệnh, tắt một service, và vấn đáp từng người: ít bộ phận, mỗi người giải thích được phần mình.

| Quyết định | Chọn | Đã cân nhắc | Lý do |
|---|---|---|---|
| Ngôn ngữ | Giữ Python/FastAPI | Viết lại bằng Node/Express | Mã, test (1070 xanh trên 1074 chọn) và client đã có. Viết lại không thêm điểm nào |
| Gateway | **Envoy** | Traefik, Kong OSS, Nginx | Có sẵn `jwt_authn` đọc JWKS của Keycloak (+0,25 JWT tại gateway), `ext_authz`, `local_ratelimit`, `circuit_breakers` và outlier detection (+0,25). Kong OSS không có plugin OIDC miễn phí; Nginx cần Lua. Thiết kế Envoy đã có ([envoy-gateway-design](../course/soa/envoy-gateway-design.md)) |
| Hàng đợi | **RabbitMQ**, quorum queue | Redis Streams, Kafka; không dùng broker (đồng bộ hoặc job quét) | Dùng đúng một việc: dọn dữ liệu cá nhân khi thành viên rời nhà, bị hạ mức hoặc khách demo hết hạn (§5): một bên phát, hai bên nhận, không được mất, không ai chờ. `x-delivery-limit` + dead-letter cho DLQ không cần mã. Không dùng cho thư cảnh báo, dữ liệu cho text2sql hay SSE, vì mã hiện tại đã có cơ chế đúng hơn cho từng việc (§5) |
| Cơ sở dữ liệu | **Mỗi service một database riêng**: `account-db` (PostgreSQL), `energy-db` (TimescaleDB), `copilot-db` (PostgreSQL + pgvector); text2sql giữ database của nó (PostgreSQL + Qdrant) | Một instance chung, mỗi service một schema | Đề đòi mỗi service có dữ liệu riêng: dùng chung instance thì vẫn một điểm lỗi, một mật khẩu, và dễ join chéo. Mỗi service có `DATABASE_URL`, role và alembic riêng; không khóa ngoại chéo database. Mỗi service migrate lúc khởi động (hoặc container `migrate` riêng của nó). Chi phí: thêm 2 container Postgres, mất giao dịch xuyên service (đã có saga + outbox thay thế) |
| Danh tính | Giữ Keycloak | | Đã chạy; Envoy kiểm JWT bằng JWKS của nó |
| Agent Text2SQL | **Service thứ 4 chính thức**, repo `wattprint-agent`, database riêng (PostgreSQL + Qdrant), **không đọc `energy-db`** | Đọc view `copilot_ro` trực tiếp trên `energy-db`; route đọc của energy | Đọc thẳng vào DB của service khác là chia sẻ database trá hình (và token phạm vi hiện nằm trong `energy-db`). Route đọc không dùng được vì agent sinh SQL tự do. Cách đúng: **bản đọc riêng** (read model), xem mục dưới |

## 2. Kiến trúc đích

![Envoy trước account, energy, copilot, text2sql; RabbitMQ cho sự kiện](../diagrams/target-architecture.svg)

*Hình 1. Kiến trúc đích. Cổng 11093 chỉ còn Envoy mở ra ngoài.*

![Mỗi service một database riêng](../diagrams/target-data.svg)

*Hình 2. Dữ liệu đích: không service nào ghi hay có khóa ngoại sang database khác.*

| Service | Sở hữu (mô-đun hiện có) | Bảng | Process |
|---|---|---|---|
| **account** | `auth` + nửa thành viên của `home` (members, invites, khách demo, đồng ý, nhật ký gửi ra ngoài) | database `account-db`: `tb_users`, `tb_user_preference`, `tb_consent`, `tb_home_member`, `tb_home_invite`; mới: `tb_deletion_saga`, `tb_outbox` | account-api, vòng phát outbox và quét saga trong lifespan |
| **energy** | hồ sơ nhà, `energy`, `expect`, `billing`, `nilm`, `ops`, `insight`, công cụ dữ liệu của Wappi | database `energy-db` giữ `public`, `ai`, `copilot_ro`, `tb_scope_token`, `etl`, `tb_outbound_log` (nhật ký gửi ra ngoài của energy); mới: `tb_processed_message` | energy-api, insight, nilm, replay |
| **copilot** | trò chuyện Wappi, LLM, guard, hội thoại, giọng nói, tìm tài liệu | database `copilot-db`: `ai_conversation`, `ai_message`, `ai_speech`, `ai_tool_call`, `tb_document`, `tb_chunk`, `tb_outbound_log` (của copilot); mới: `tb_processed_message` | copilot-api |

**Vì sao chia như vậy** (căn cứ mã, không theo mô-đun cho đẹp): nhóm energy gồm `expect`, `billing`, `nilm`, `ops`, `insight` gọi nhau trong một giao dịch theo từng nhà, `nilm` đẩy checkpoint cùng giao dịch ghi ước tính, hóa đơn đọc continuous aggregate. Tách chúng là biến mỗi lần làm mới hóa đơn thành lời gọi mạng nằm trong vòng lặp, không có lợi gì. Danh tính, đồng ý và thành viên chỉ bị vài tác vụ phía energy đọc (thư, chi tiết thành viên của theo dõi và kế hoạch), nên cắt rẻ. Copilot sở hữu bảng riêng và chỉ **đọc** số liệu. Đồng ý đi qua header `X-Consents`; nhật ký gửi ra ngoài (`common/outbound.py:105-135`, 15 chỗ gọi) **mỗi service tự ghi vào bảng của mình**, và `GET /users/me/outbound` ở account gộp kết quả từ energy và copilot.

Không tách: `billing`, `insight`, `expect`, `nilm`, `ops` ra khỏi energy; không mở route nạp số đo qua HTTP (replay nạp trong process, chưa có thiết bị thật gửi); không dùng chung bảng hay view với text2sql (xem mục read model).

**Text2SQL và dữ liệu của energy (read model).** Agent sinh SQL tự do nên cần bảng để truy vấn; nó không được trỏ vào `energy-db`. Giải pháp chuẩn là bản đọc riêng nuôi bằng **kéo có watermark**, không phải đẩy: energy công bố `GET /internal/export/{dataset}?since=<watermark>&limit=` (khóa dịch vụ, phân trang, ổn định theo khóa) cho các tập `home`, `device`, `series`, `reading_1h`, `reading_1d`, `bill`, `bill_item`, `alert`, `suggestion`, `forecast_snapshot`, ước tính thiết bị; worker nạp có sẵn của agent (`backend/modules/text2sql/worker.py:60-90`: hàng đợi Postgres `SKIP LOCKED`, thử lại có backoff, `recover_stale`) kéo theo lịch và upsert vào schema `analytics` trong `text2sql-db`; SQL do agent sinh ra chỉ chạy trên đó bằng role chỉ đọc. Không đẩy qua RabbitMQ vì bảng giờ/ngày có hàng triệu dòng, broker không phải đường chở khối lượng, còn agent đã có sẵn cơ chế lịch và thử lại. Hệ quả: (1) hợp đồng giữa hai service là các tập xuất đã công bố, không phải bảng; (2) lọc theo nhà làm trong DB của text2sql: copilot gửi claim có chữ ký (HMAC bằng khóa dịch vụ đã có) mang **cả `home_id` và `detail`**, vì độ chi tiết gắn với phiên, không gắn với nhà (hôm nay `tools.py:813` ghi `ScopeToken(home_id, detail)`; `watches.py:103-115` hạ về `daily` khi `tb_home_member.detail = 'daily'`; `copilot_ro.current_detail()` chặn view `_1h`); text2sql đặt `app.home_id` và `app.detail` và chỉ cho SQL sinh ra chạy trên các view `security_barrier` trong `analytics` lọc theo hai giá trị đó, chặn view giờ khi `detail = daily` (cùng quy tắc `.claude/rules/copilot.md`); (3) text2sql trễ theo chu kỳ kéo (vài phút), chấp nhận được cho câu hỏi phân tích; (4) khi energy sập, text2sql vẫn trả lời từ bản đã có, đây là điểm chứng minh cô lập lỗi; (5) lời gọi kéo là một chặng đồng bộ thật nên theo đủ quy tắc §4 (timeout, thử lại, 4xx với 503/504). Hai điều kiện để bản đọc không sai: **(a) kéo lại cửa sổ làm mới**: `reading_1h` được tính lại trong 30 ngày, `reading_1d` trong 60 ngày (`docs/database/design.md:111`) và hóa đơn được làm mới hằng giờ tại chỗ (`insight/services/jobs.py:44-57`, mỗi 3600 s ở `insight/worker.py:30`), nên mỗi tập có `lookback` bằng cửa sổ của nó (`reading_1h` và `device_estimate_1h` 30 ngày, `reading_1d` và `device_estimate_1d` 60 ngày; `bill`: kỳ hiện tại và kỳ trước, **chưa kiểm mã billing**, kiểm trước D2), watermark tính từ `now - lookback`, upsert theo khóa nên kéo lại an toàn, tránh trường hợp kéo lúc 10:05 rồi giữ mãi giờ 10:00 mới có 5 phút số liệu; **(b) tập xóa**: kéo theo watermark không thấy dòng bị xóa, nên energy ghi `tb_erased_home(home_id, erased_at)` trong `erase` và `GET /internal/export/erased?since=` trả danh sách; text2sql xóa toàn bộ `analytics` của nhà đó khi kéo thấy (đây là bước dọn thứ ba của xóa tài khoản và khách hết hạn, không ai chờ nên không thêm bước vào saga); dữ liệu bị energy xóa theo thời hạn (`drop_chunks`, `design.md:113-120`) text2sql áp cùng thời hạn bằng cấu hình dùng chung. Chỉ xuất bảng tổng hợp giờ/ngày, không xuất số đo thô. **Chưa kiểm:** khối lượng kéo lần đầu cho dữ liệu replay; quyết cỡ của mốc D2.

**Phần còn lại của `energy-db`.** Theo dõi tùy chỉnh của người dùng (`insight/services/watches.py:96-130`, `run_sql`) chạy SQL đã lưu trên các view `copilot_ro` bằng `tb_scope_token` ngay trong energy. Đó là việc nội bộ của energy, nên `copilot_ro`, `tb_scope_token` và `copilot_database_url` **ở lại `energy-db` làm view nội bộ của insight**; text2sql thôi trỏ vào chúng. Data mart `ai` (`ai.dim_*`, `ai.fact_*`, `ai.sync_dim_*`, `ai.metric_definition`; `docs/database/design.md:78`) cũng ở lại energy, vì đang được `auth/services/account.py:43-47` xóa theo người dùng và sẽ chuyển vào `erase` của energy; schema `analytics` của text2sql thay thế vai trò của nó cho agent, không đồng bộ ngược.

### Endpoint và lỗi nghiệp vụ 4xx (đã có mã, chỉ đổi chỗ chạy)

| Service | Số route | Ví dụ 4xx theo quy tắc |
|---|---|---|
| account | 18: `/users/*`, `/demo/*`, mời/nhận/rời nhà | 409 `already_has_home`, 403 `guest_cannot_join`, 409 `home_has_members`, 429 `invite_rate_limited` |
| energy | ~31: `/homes/current`, `/energy/*`, `/billing/*`, `/insights/*`, `/expected` | 403 `detail_restricted`, 403 `home_read_only`, 404 `device_not_found` |
| copilot | 9: `/copilot/chat` (SSE), hội thoại, phản hồi, giọng nói | 429 `copilot_rate_limited`, 403 `consent_required` |

Mỗi service xuất `openapi-<service>.json`; route nào ném `AppError` khai thêm `responses={4xx: ErrorBody}` (hiện hợp đồng chỉ khai 200/201/204/422). Mỗi service có `GET /health` (503 khi mất DB, đã sửa ở `36d58da`).

## 3. Gateway

Envoy là điểm vào duy nhất (cổng 11093, giữ nguyên địa chỉ để web và app không đổi `API_BASE_URL`). Chỉ làm chính sách, không có luật nghiệp vụ:

| Việc | Cách |
|---|---|
| Kiểm JWT (RS256, `iss`, `aud`, JWKS từ Keycloak) | `jwt_authn` |
| Lấy nhà, vai trò, mức chi tiết, đồng ý của người gọi | `ext_authz` gọi `GET account /internal/authz`; trả luôn đủ header `X-Account-Id`, `X-Home-Id`, `X-Home-Role`, `X-Home-Detail`, `X-Home-Demo`, `X-Home-Owner`, `X-Consents`, `X-User-Roles` (giá trị `none` khi rỗng để header client gửi không lọt qua). Service dùng lại tên `Membership*` hiện có, dựng từ header. Thứ tự route quan trọng: `/homes/current/{members,invites,membership}` đứng trước tiền tố `/homes/current` |
| Route công khai (không token) | `/api/v1/health`, `GET /demo/homes`, `POST /demo/homes/{key}/guest`, `GET /homes/provinces`: `jwt_authn` không `requires` và `ExtAuthzPerRoute{disabled:true}` |
| Tạo người dùng lần đầu | `/internal/authz` nhận cả header `authorization` (`allowed_headers`) vì lần đăng nhập đầu phải tạo dòng `tb_users` (`auth/services/user.py:13-33`): đây là GET có ghi |
| Định tuyến | theo tiền tố `/api/v1/*`: `/users`, `/demo`, `/homes/invites`, `/homes/current/{invites,members,membership}` về account; `/copilot` về copilot; còn lại về energy. `/internal/*` trả 404 |
| Timeout theo route | 2 s health, 5 s đọc nhẹ, 15 s mặc định, 30 s `/copilot`, SSE: không timeout tổng, `idle_timeout` 300 s (energy stream) và 150 s (chat, lớn hơn 120 s của Text2SQL) |
| Thử lại | chỉ GET (khớp `:method`, vì `retry_policy` không lọc theo method), **1 lần** ở Envoy; thử lại giữa service do `http.py` lo. Không để hai tầng cùng thử (tối đa 9 lần) |
| Giới hạn tốc độ | `local_ratelimit` chỉ là **trần tải tổng** của Envoy, bảo vệ khi bị tràn. Không đặt hạn mức theo IP: web đi qua BFF nên mọi yêu cầu mang IP máy chủ Next (kể cả `GET /demo/homes`, `/homes/provinces`), còn Expo hôm nay chỉ gọi `GET /users/me` và đăng xuất (`wattprint-expo/docs/client-state.md`). Khách demo giữ ở account: tạo khách chỉ do máy chủ Next gọi, kèm `x-demo-secret`, IP người xem đi trong `X-Demo-Visitor` (`auth/routes/demo.py:38-41`, `demo.py:44-67`). Hạn mức theo người **giữ ở service** vì cần danh tính và DB: 20 tin/phút ở copilot (`conversations.py:14`), 30 lần giọng nói (`copilot.py:131-149`). Đăng nhập đi thẳng tới Keycloak, không qua API |
| Breaker và bulkhead | `outlier_detection` là breaker (đẩy host lỗi ra), `circuit_breakers.max_requests` thực chất là bulkhead (giới hạn đồng thời); gọi đúng tên khi vấn đáp (+0,25) |
| Mã yêu cầu và IP thật | Envoy sinh `X-Request-Id` (hôm nay không có middleware nào, nên không lần được một yêu cầu qua nhiều service); mỗi service ghi mã này vào log và chuyển tiếp khi gọi service khác. IP khách (cho Expo gọi trực tiếp) qua `xff_num_trusted_hops` và uvicorn `--proxy-headers` |
| TLS | kết thúc ở Envoy khi chạy thật; compose giữ HTTP trong mạng nội bộ |

Hành vi đổi: hiện nay Keycloak chết thì API trả 503 (K3); sau gateway, JWKS không tải được lúc cache nguội thì `jwt_authn` trả 401. Ghi lại như một kết quả đo.

**Điều đã kiểm trong mã và quyết định thiết kế này.** (1) Web là BFF: trình duyệt chỉ gọi route của Next, máy chủ Next mới gọi API (`apps/dashboard/features/copilot/server.ts:100-107`, `lib/http.ts:51-70`), còn Expo gọi thẳng API (`src/env.ts:10`, `src/lib/http.ts:105`): hai loại client, một địa chỉ, nên có một điểm vào là đúng, nhưng với web nó đứng sau Next chứ không đối diện trình duyệt. (2) JWT hôm nay kiểm trong FastAPI (`auth/services/token.py:9-27`) với cấu hình issuer/JWKS tách đôi cho compose (`config.py:15-22`): chuyển sang `jwt_authn` là **dời** chỗ kiểm chứ không thêm chỗ thứ hai, service thôi tải JWKS. (3) `ext_authz` là một lời gọi thêm cho mỗi yêu cầu có đăng nhập, và account chết thì mọi route có đăng nhập trả 503 (route công khai và `/health` vẫn sống). Đó là chi phí thật của việc gom quyền theo nhà vào một chỗ; nó được đo như một kịch bản lỗi (E3), không giấu. (4) SSE và gọi dài: luồng energy 10 phút (`dashboard.py:21`), chat tới 4 vòng công cụ cộng 120 s của Text2SQL (`tools.py:828`), nên route SSE không có timeout tổng, chỉ `idle_timeout`, tắt buffer, **không thử lại POST**. (5) Hạn mức theo người, đồng ý, thành viên, timeout LLM giữ ở service: gateway không có danh tính đủ để làm.

## 4. Giao tiếp giữa service

**Đồng bộ**, qua một module `app/common/http.py`: GET được thử lại, POST/PATCH/DELETE không (trừ khi có `Idempotency-Key`). Mất kết nối → 503 `<svc>_unavailable` kèm `Retry-After`; quá hạn → 504 `<svc>_timeout`; 4xx của bên kia giữ nguyên. Mỗi đích có breaker (5 lỗi liên tiếp mở 30 s) và bulkhead (`asyncio.Semaphore`, đầy thì 503 ngay). Địa chỉ từ biến môi trường `ACCOUNT_URL`, `ENERGY_URL`, `COPILOT_URL`, `RABBITMQ_URL`; `/internal/*` xác thực bằng `X-Service-Key`.

| Từ → tới | Lời gọi | Timeout (nối / tổng) | Thử lại | Khi lỗi |
|---|---|---|---|---|
| Envoy → account | `/internal/authz` | 0,5 / 2 s | 0 | 503 (`status_on_error`) |
| account → energy | xem nhà demo; xóa dữ liệu (saga) với `Idempotency-Key = <saga_id>:energy` | 0,5 / 2 s; xóa 0,5 / 10 s | 2 (GET), xóa idempotent nhờ khóa | 503/504; saga giữ trạng thái chờ |
| account → copilot | xóa hội thoại (saga) với `Idempotency-Key = <saga_id>:copilot` | 0,5 / 10 s | 2 (idempotent nhờ khóa) | như trên |
| energy (insight) → account | danh sách người nhận thư | 1 / 3 s | 2 | bỏ qua, lần chạy sau gửi bù (như hiện nay) |
| copilot → energy | thông tin nhà đầu phiên chat | 0,5 / 2 s | 2 | 503 `copilot_unavailable` trước khi mở luồng |
| copilot → text2sql | `POST /api/chat` (SSE) kèm claim `home_id` + `detail` có chữ ký | 1 / 120 s giữa hai gói tin (httpx, `tools.py:828`; tổng bị chặn bởi 4 vòng chat và `idle_timeout` 150 s của Envoy) | không (SSE đã bắt đầu thì không phát lại) | báo lỗi công cụ, chat vẫn trả lời; đây là chặng của `query_data` |
| copilot → energy | `POST /internal/tools/{name}` kèm `Idempotency-Key` | 1 / 30 s | 1, được phép vì có khóa | kết quả công cụ báo lỗi, chat vẫn trả lời (như K1 hiện nay). Thêm `POST /internal/tools/query_data/scope` xin token phạm vi, **chỉ tồn tại đến D2** |
| text2sql → energy | `GET /internal/export/{dataset}?since=` | 1 / 30 s | 2, GET idempotent, backoff | worker giữ watermark, kéo lại lượt sau; text2sql vẫn trả lời từ bản đã có |
| account → Keycloak | xóa người dùng | 10 s | vòng thử lại có backoff | saga ở `IDENTITY_DELETING` |

## 5. Luồng nhiều bước và luồng bất đồng bộ

**Luồng nhiều bước có hoàn tác: xóa tài khoản** (đi qua account, energy, copilot, Keycloak; hiện chạy trong một giao dịch, commit ở `account.py:63`, rồi mới gọi Keycloak ở `:65-73`: Keycloak từ chối hoặc chết thì dữ liệu đã mất, người gọi nhận 503, và lần đăng nhập sau tạo lại hồ sơ rỗng). Account điều phối **bằng HTTP đồng bộ**, trạng thái lưu ở `tb_deletion_saga`:

| Bước | Việc | Hoàn tác được? |
|---|---|---|
| 0 | Kiểm quy tắc: còn thành viên khác → 409 `home_has_members`; đã có saga mở → 409 `account_deleting` | không cần |
| 1 | account: `is_active=false` (authz trả 403), thu hồi lời mời chưa dùng (nhận mời trả 409 `home_closing`), ghi saga `REQUESTED` | **có**: bật lại `is_active`, mở lại lời mời |
| 2 | account → energy `POST /internal/users/{id}/erase`: luôn xóa theo dõi, kế hoạch, phản hồi cảnh báo, nhật ký thông báo của người dùng; nếu là chủ nhà không còn thành viên thì xóa thêm số đo và nhà (một giao dịch ở energy, idempotent) → `ENERGY_ERASED` | không (dữ liệu đã mất). Chỉ hoàn tác bước 1 khi energy trả **4xx rõ ràng**; gặp 503/504 thì thử lại lệnh xóa (có thể energy đã commit) |
| 3 | account → copilot `POST /internal/users/{id}/erase`: xóa hội thoại và nhật ký gửi ra ngoài → `COPILOT_ERASED` | không: thử lại, lỗi mãi thì báo người vận hành |
| 4 | account → Keycloak xóa người dùng (204 hoặc 404 đều thành công), backoff 1 phút đến 1 giờ | không: thử lại; người dùng vẫn vô hiệu |
| 5 | account xóa thành viên, đồng ý, tùy chọn, người dùng → `DONE` | |

Chạy lại cùng lời gọi luôn an toàn. `DELETE /users/me` chờ tối đa 8 s: xong thì 204 (web không đổi), chưa xong thì 202 kèm `saga_id`; một tác vụ quét mỗi 60 s gửi lại lệnh cho saga treo quá 2 phút. Hoàn tác saga `REQUESTED` chỉ khi energy trả 4xx rõ ràng; gặp 503/504 thì không hoàn tác mà thử lại, kể cả khi dò thấy nhà còn nguyên (nhà của thành viên không bị xóa nên phép dò không chứng minh gì). Hai mốc thời gian đặt qua biến môi trường để demo rút ngắn. Hai endpoint `erase` này cũng là logic dọn của xóa tài khoản không phải chủ nhà và của khách demo hết hạn (`auth/services/demo.py:209-224`, tới 500 khách một ngày), nhưng khách hết hạn **đi qua sự kiện** `account.guest.expired` (xem dưới): consumer ở energy và copilot gọi cùng hàm `erase`. Bỏ khóa ngoại sang `tb_users` mà không có đường dọn này sẽ để lại dòng mồ côi. Đây là **trạng thái chờ + hoàn tác ngược** mà đề yêu cầu.

**Luồng thứ hai: tạo khách demo** (`auth/services/demo.py:228-260`) đi qua Keycloak, account (người dùng, thành viên) và energy (nhà demo còn tồn tại). Lỗi thật nằm ở đây: `kc.delete` thất bại chỉ ghi log (`:183-189`), `_purge` chỉ quét dòng `tb_users` (`:209-225`) nên tài khoản Keycloak không có dòng người dùng không bao giờ bị dọn, và nếu `kc.delete` ném lỗi trong khối `except` thì lỗi gốc bị thay (`:255-259`). Đích: bảng `tb_guest_provision` (`username` định trước như `demo.py:237`, `sub` điền khi biết, `state`, `expires_at`) trong account. Keycloak tự cấp `sub` (`demo.py:181` đọc từ `Location`), nên khóa ghi trước là **username**, và dọn mồ côi bằng `GET /users?username=...&exact=true`. Nhà demo còn tồn tại là điều kiện **kiểm trước mọi tác dụng phụ** (energy `GET /internal/homes/{key}` ở bước 0, như `demo.py:234` hôm nay), không phải một bước của saga. Luồng này là **hoàn tác + trạng thái chờ giữa account và Keycloak**; luồng nhiều service bắt buộc của đề là xóa tài khoản (account, energy, copilot, Keycloak). Mình không gắn energy vào saga khách demo cho đủ số:

| Bước | Việc | Hoàn tác |
|---|---|---|
| 0 | energy `GET /internal/homes/{key}`: nhà demo còn đó, nếu không 404 ngay | không có tác dụng phụ |
| 1 | ghi `PROVISIONING` kèm `username` **trước** khi gọi Keycloak | xóa dòng |
| 2 | Keycloak tạo người dùng | `kc.delete(sub)` |
| 3 | account tạo `tb_users`, `tb_home_member` | xóa hai dòng |
| 4 | `ACTIVE` | |

Lỗi ở bước 2-3: hoàn tác ngược. Nếu chính hoàn tác thất bại (Keycloak không trả lời) thì trạng thái thành `ORPHAN` và vòng quét xóa Keycloak theo `username` hoặc `sub` với backoff (404 là thành công): đây là **trạng thái chờ quan sát được** và đóng lỗ rò hiện nay. Khách hết hạn theo `expires_at`: quét chuyển `EXPIRING`, phát một sự kiện (xem dưới), xóa Keycloak, xóa dòng.

**Ghi từ lượt chat (copilot → energy).** Công cụ tạo theo dõi và kế hoạch chạy trong vòng chat (`copilot/services/chat.py:396`) và được commit ở đầu vòng sau (`:360`); lỗi LLM hoặc đứt kết nối sau đó để lại bản ghi mà câu trả lời không lưu (`:431-436`, `:297`). Khi tách, mỗi lời gọi ghi mang `Idempotency-Key = <reply_id>:<vòng>:<chỉ số lời gọi>` (hoặc id lời gọi công cụ của LLM; chỉ số riêng lẻ `i` ở `chat.py:394` bắt đầu lại mỗi vòng nên sẽ trùng giữa vòng 0 và vòng 1); energy lưu khóa trong `tb_idempotency` và trả lại kết quả cũ khi trùng. Đây cũng là điều kiện để `http.py` được thử lại POST (§4). **Chưa kiểm:** `create_watch` có chống trùng sẵn hay không.

**Luồng phụ qua RabbitMQ (+0,5): dọn dữ liệu cá nhân mà không ai chờ và không được mất.** Ba sự kiện account → energy và copilot: `account.member.removed`, `account.member.changed` (hạ về `daily`), `account.guest.expired`. Hôm nay hai việc đầu là import trễ `copilot` và `insight` trong cùng giao dịch (`home/services/members.py:138-150`), việc thứ ba là vòng lặp đồng bộ tới 500 khách một ngày trong `_purge`. Dùng broker ở đây vì một bên phát, hai bên nhận (topic), việc xóa phải tới nơi dù bên kia đang tắt (outbox + quorum + DLQ), và xóa đồng bộ trong request sẽ buộc "rời nhà" phụ thuộc energy và copilot đang sống. Cơ chế: account ghi `tb_outbox` cùng giao dịch, một vòng nền trong lifespan của account đọc outbox, phát lên exchange `wattprint.events` với publisher confirm rồi đánh dấu đã gửi. Consumer ghi `(consumer, event_id)` vào `tb_processed_message` **cùng giao dịch với tác dụng**, trùng thì bỏ qua (idempotent). Queue quorum, `x-delivery-limit: 5`, `x-dead-letter-exchange`: consumer lỗi thì `nack` **có requeue**, sau 5 lần giao broker chuyển tin vào `<queue>.dlq` (nack không requeue sẽ vào DLQ ngay và không thấy được 5 lần giao). Bằng chứng demo: phát một tin sai từ giao diện RabbitMQ → thấy 5 lần giao lại rồi nằm trong DLQ; phát cùng một tin tốt hai lần → chỉ một tác dụng.

**Cố ý không dùng broker cho:** (1) thư cảnh báo và thư tuần: đã có claim `tb_notification_log` + `notified_at` + thử lại theo lượt 60 s (`insight/services/mail.py:191-259`); sau khi tách chỉ thêm lời gọi lấy người nhận (§4). Còn một khe hở thật: SMTP gửi xong mà commit lỗi thì lượt sau gửi lại (`mail.py:247-259`), sửa bằng claim → gửi → đánh dấu `SENT` kèm quét claim treo (mốc E4). (2) Dữ liệu cho text2sql: kéo theo watermark (§2). (3) SSE của dashboard: poll DB 3 s (`energy/routes/dashboard.py:76,96`), hướng `LISTEN/NOTIFY` nếu cần (có `shortcut:` sẵn). (4) Telegram: chỉ dùng cho phản hồi, một lần, không thử lại, có chủ ý (`common/notify.py:15-40`). Không có push điện thoại nào trong `wattprint-expo`.

Khác bản thiết kế đầy đủ: (1) saga xóa tài khoản điều phối bằng HTTP, không qua outbox và hàng đợi trả lời, vì người dùng đang chờ 204 và demo "tắt một service" hiện ngay ở trạng thái chờ; (2) **không có bảng chiếu thành viên `member_ref`** ở energy: ba chỗ cần chi tiết thành viên (`insight/services/watches.py:107,156,240`, `plans.py:314`) gọi account qua HTTP có cache ngắn. Quy tắc **đóng khi lỗi**: account không trả lời thì coi thành viên là `daily` (không lộ số liệu mịn); chủ nhà của kế hoạch lấy từ `X-Home-Owner`. Nếu thấy rườm, quay lại bảng 3 cột `member_ref` nuôi bằng chính consumer sự kiện đã có.

## 6. Hiện trạng và khoảng cách

| Đề bài | Hiện nay | Khoảng cách |
|---|---|---|
| M2: 3 service, mã và dữ liệu riêng | 2 khối (backend, agent). Bốn process backend chung repo, chung ảnh Docker, chung DB | Tách mã (3 điểm vào, 3 Dockerfile), tách dữ liệu (3 database + database của text2sql, bỏ 10 khóa ngoại chéo, role riêng) |
| M3: OpenAPI mỗi service, ≥1 4xx | khoảng 57-58 route (đếm lại ở A), một tệp, không khai 4xx | 3 tệp, khai 4xx |
| M4: gateway | Không có; dashboard gọi thẳng FastAPI | Envoy |
| M5: timeout, thử lại, 4xx vs 503/504, `/health` | Có timeout ngoài; không thử lại; không bao giờ 504; mất DB đã sửa thành 503; chỉ api có `/health` | `http.py`, 504, `/health` mỗi service |
| M6: luồng ≥2 service có hoàn tác | Có (khách demo + Keycloak, xóa tài khoản): thực chất 1 service + Keycloak | Saga ba service |
| M7: `docker compose up` | Hai lệnh (agent compose riêng) | Gộp bằng `include:` |
| M8: Postman, lỗi có số đo | 14 request, K1-K6 đã đo | Chạy lại qua gateway; đo thêm: tắt account, tắt energy, tắt copilot |
| B1 | Không có broker | RabbitMQ luồng thành viên |
| B2 | JWT kiểm ở FastAPI | Envoy |
| B3 | Một cơ chế gần breaker cho LLM | Breaker và bulkhead ở `http.py` và Envoy |
| B4 | CI chỉ chạy ruff và kiểm ranh giới | Thêm job pytest (service container TimescaleDB) và newman |

Mối ghép chặt nhất, quyết định thứ tự làm: (a) 12 chỗ import `Membership*` của `home` ở mọi mô-đun; (b) 10 khóa ngoại sang `tb_home`/`tb_users`; (c) công cụ Wappi (`copilot/services/tools.py:22-39`) đọc trực tiếp `billing`, `energy`, `expect`, `insight` bằng các cấu trúc nội bộ (pandas, driver dự báo) mà không route công khai nào trả về; (d) SQL thô chéo dịch vụ ở `insight/services/mail.py:175,313` và `auth/services/account.py:43-58`.

## 7. Kế hoạch theo mốc

Mỗi mốc kết thúc bằng một hệ thống **chạy được và đáp ứng thêm một nhóm yêu cầu**, nên dừng ở mốc nào cũng có thứ để bảo vệ. Cỡ: S dưới nửa ngày, M một đến hai ngày, L ba ngày trở lên (một người, gồm sửa test). Tổng cỡ khoảng 30-35 người-ngày (25-30 trước khi thêm D2; chưa tính lại từng mốc). Sau A, B1-B2 (account), B3 (copilot) và B4 (DB, role, migrate) chạy song song được. Chuẩn xuất phát: 1070 test xanh, newman 14/14, `module boundaries ok`.

| Mốc | Việc | Cỡ | Đạt | Kiểm |
|---|---|---|---|---|
| **A. Cổng vào, chưa tách** | A1 `check_boundaries.py` thêm bản đồ `SERVICE` và mức nền ~20 import chéo, CI fail nếu tăng (S). A2 `app/common/identity.py`: `Membership*` dựng từ header sau cờ `TRUST_GATEWAY_HEADERS` + `GET /internal/authz` (đọc `tb_home_member` hiện có, M). A3 Thêm Envoy vào compose phía trước monolith, bật cờ, đóng cổng api (M). A4 `app/common/http.py` (timeout, thử lại, 503/504, breaker, bulkhead) và `/health` (S) | ~M+M+M+S | M4, B2, B3, phần M5 | không token → 401; token đúng → 200; token sửa 1 ký tự → 401; `X-Home-Id` giả không có tác dụng; newman qua gateway |
| **B. Tách mã và dữ liệu** | B1 Chuyển thành viên, lời mời, khách demo, xóa tài khoản về `auth` (M). Lý do không còn là import `Membership*` (sau A2 chỉ còn 7 tệp ngoài `home`, tổng 23 import `home.api`) mà là để account sở hữu trọn nhóm dữ liệu này. B2 Gỡ SQL chéo: thư (`mail.py:175,313`), xóa tài khoản (`account.py:43-58`), nhật ký gửi ra ngoài mỗi service một bảng, đồng ý qua header, `_is_demo_home` (join `User` theo email, `home/services/home.py:68-74`) thành `X-Home-Demo`, nhà demo qua `GET energy /internal/homes/{id}`, hai endpoint `erase` (M). B3 Chuyển công cụ dữ liệu của Wappi sang energy `POST /internal/tools/{name}`; copilot giữ `search_documents` và vòng lặp LLM (**L**, bước lớn nhất). B4 Tạo `account-db` và `copilot-db` (hai container Postgres mới), chuyển bảng bằng `pg_dump`/`COPY` theo từng service, bỏ 10 khóa ngoại, mỗi service `DATABASE_URL` và role riêng, alembic riêng (tách `alembic/versions` theo service); sửa `scripts/seed_demo_homes.py:130-206` và `seed_demo_plans.py:25` (ghi nhiều schema một giao dịch, dùng role chủ) (M+). B5 Ba điểm vào, ba Dockerfile **chỉ copy `app/common` và mô-đun của mình** (ảnh nào cũng chứa toàn bộ mã thì giám khảo sẽ vặn lại "mã riêng"), compose, cụm Envoy theo service, mức nền import chéo về **0** (M) | M+M+L+M+M | M3 (sau E1), M7; **M2 chỉ đủ sau D2** | `pytest -m migrations`; `tests/db/test_roles.py` thêm ca cho `svc_*` (service account không kết nối được `energy-db`); `docker compose up` mọi container healthy |
| **C. Luồng nhiều bước** | C1 Saga xóa tài khoản bằng HTTP + `tb_deletion_saga` + tác vụ quét (M). C2 Kiểm web chấp nhận 202 ở `DELETE /users/me` (S). C3 Khách demo: `tb_guest_provision`, kiểm nhà trước, hoàn tác ngược, `ORPHAN` và quét xóa Keycloak theo username (M) | M+S+M | **M6** (xóa tài khoản đủ; khách demo thêm trạng thái chờ) | thành công 204; Keycloak chết → 202 rồi quét hoàn tất; energy trả 4xx → `COMPENSATED`, người dùng hoạt động lại; energy tắt → 202, saga chờ, bật lại thì quét hoàn tất (không hoàn tác); nhận mời khi đang xóa → 409; tắt Keycloak khi tạo khách → hoàn tác không được → `ORPHAN`, bật lại thì quét xóa |
| **D. Hàng đợi** | D1 RabbitMQ vào compose, `aio-pika`, `tb_outbox`, `tb_processed_message`, ba sự kiện (`member.removed`, `member.changed`, `guest.expired`), consumer ở energy và copilot, thay import trễ ở `members.py:138-150` và vòng xóa trong `_purge` (L). D2 Read model cho text2sql: energy `GET /internal/export/{dataset}?since=`, worker nạp của agent kéo vào schema `analytics` với view `security_barrier` theo `home_id` + `detail`, copilot ký claim, ngắt text2sql khỏi `energy-db` (**L**, sửa cả `wattprint-agent`; không phụ thuộc RabbitMQ). **Đường tạm từ B đến D2:** text2sql vẫn đọc `copilot_ro` trong `energy-db`; copilot xin token qua `POST energy /internal/tools/query_data/scope` (không ghi chéo DB); trong khoảng này **chưa được nói** "không service nào chạm DB của service khác" | L+L | **B1**, **M2** (đủ) | gỡ thành viên → theo dõi và hội thoại biến mất ≤5 s; phát hai lần → một tác dụng; tin hỏng → DLQ sau 5 lần |
| **E. Kiểm thử và CI** | E1 OpenAPI mỗi service khai 4xx; Postman tách theo service (S). E2 Job pytest với service container TimescaleDB + newman trên `compose up` (M). E3 Đo lại sáu kịch bản lỗi qua gateway, thêm tắt từng service; đo trước và sau (M). E4 Thư cảnh báo: claim → gửi → `SENT` và quét claim treo (S) | S+M+M+S | M3, **M8**, B4 | Actions xanh; bảng số liệu trước/sau |

**Thứ tự và điểm dừng.** A trước vì không đổi hành vi nghiệp vụ và mở khóa mọi thứ sau (header danh tính). B1 trước B2-B4 vì mọi mô-đun import `Membership*`. Nếu cạn thời gian: sau A đã có gateway, JWT, breaker, bulkhead, `/health` (M4, M5, B2, B3) mà chỉ là monolith, **chưa đạt M2**; M2 cần B **và D2** (text2sql ngắt khỏi `energy-db`), nên B và D2 không bỏ được; trước D2 chưa được nói "không service nào chạm DB của service khác". D2 chỉ cần B (kéo qua HTTP), không cần RabbitMQ; C, D1 và D2 độc lập nhau, làm song song được sau B. Vì mỗi người giữ một service sau B, mỗi người tự giải thích được mã của mình trong vấn đáp.

## 8. Rủi ro

| Rủi ro | Giảm thiểu |
|---|---|
| `ext_authz` đặt account vào đường đi của mọi request | tra cứu có chỉ mục, `status_on_error: 503`; cùng miền lỗi với DB và Keycloak hiện nay. Account chết thì mọi route có đăng nhập trả 503, route công khai và `/health` vẫn sống: đo như một kịch bản lỗi ở E3 và nói rõ trong báo cáo |
| 1074 test chọn chạy giả định một process, một DB | mỗi bước nêu fixture cần đổi; chạy đủ bộ sau mỗi bước, không gộp bước |
| B3 mất tiến độ từng bước của công cụ dài (`ctx.report`) | `shortcut:` truyền NDJSON nếu người dùng thấy thiếu |
| Mất tính nguyên tử khi xóa tài khoản | saga có trạng thái chờ; bước energy vẫn là một giao dịch; chỉ hoàn tác khi chắc chắn chưa xóa |
| Bỏ khóa ngoại làm mất xóa dây chuyền | hai endpoint `erase` dùng chung cho saga, xóa khách demo hết hạn và xóa tài khoản thường |
| Bộ đếm theo instance (`members.py:34`, `demo.py:49-50`, giới hạn chat) | giữ nguyên, đúng khi mỗi service một bản (đã có comment `shortcut:`) |
| Mỗi service một database, không giao dịch xuyên service | saga + outbox + consumer idempotent thay cho giao dịch; xóa tài khoản và thành viên rời nhà là hai luồng chứng minh |

Chưa kiểm: `include:` của compose agent (cùng tên project?), NILM có thật sự chung giao dịch ghi với energy (mới thấy đọc checkpoint), web có chấp nhận 202 ở `apiFetch` hay không, timeout p99 của billing và insight (con số trên là điểm xuất phát), phần còn lại của `insight/services/plans.py`.
