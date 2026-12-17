# WattPrint backend

API, worker và cơ sở dữ liệu của WattPrint: đọc công tơ tổng của hộ gia đình, tách điện từng thiết bị (NILM), tính hóa đơn theo biểu giá bậc thang, dự báo cuối kỳ, cảnh báo, và trợ lý Wappi trả lời bằng dữ liệu của chính nhà đó.
FastAPI, TimescaleDB và Keycloak chạy bằng Docker Compose. Web và ứng dụng Android dùng chung API production tại `https://api-wattprint.ript.vn` và Keycloak tại `https://auth-wattprint.ript.vn`. Mở [Dashboard](https://wattprint-dashboard.vercel.app/).

- Repo này trên GitHub là `daFoggo/wattprint-backend`, thư mục local là `wattprint-fastapi`.
- Ứng dụng khách gồm [Dashboard Next.js](https://github.com/daFoggo/wattprint-nextjs) và Android Expo.
- Dịch vụ text2sql mà Wappi dùng cho câu hỏi dữ liệu tự do nằm trong repo này: [services/text2sql](services/text2sql/README.md).

## Chạy nhanh

```bash
git clone <repo> && cd wattprint-fastapi
docker compose up -d --wait        # không cần .env: compose mang sẵn giá trị demo của .env.example
bash scripts/smoke_up.sh           # 5 service healthy, khách demo đăng nhập, Overview trả 200
```

Cần Docker Compose v2 và 8 GB RAM trống cho Docker. Lần đầu build image và giải nén dữ liệu mẫu (nhà REFIT House 2: `dataset/archive.zip` 93 MB trong git, nở ra CSV 325 MB; mô hình NILM trong `dataset/training/artifacts.zip` 11 MB); container `seed` nạp một năm số đo và cần Internet một lần (thời tiết Open-Meteo), `analytics-setup` nối text2sql với bản đọc. Hai container đó chạy xong rồi thoát, `replay` và `nilm` chờ `seed`. Mật khẩu trong `.env.example` công khai, chỉ dùng demo; server thật xem [docs/system/deploy.md](docs/system/deploy.md).

| Cổng | Dịch vụ |
|---|---|
| `21093` | Gateway Envoy: toàn bộ API (`/api/v1/...`) |
| `21095` | Keycloak (đăng nhập, console quản trị) |
| `21099` | Mailpit (thư Keycloak gửi) |
| `21100`, `21101` | RabbitMQ UI, quản trị text2sql (chỉ loopback) |

Tài khoản demo (mật khẩu chung `DEMO_PASSWORD` = `Demo-Wattprint-2026!` trong `.env.example`; nguồn: `services/core/scripts/demo_homes.toml` và `keycloak/realm/wattprint-realm.json`):

| Vai trò | Tài khoản |
|---|---|
| Chủ nhà (owner) | `refit.house2@wattprint.local` |
| Thành viên xem đủ giờ (member, `detail=full`) | `refit.house2.member@wattprint.local` |
| Thành viên chỉ xem theo ngày (member, `detail=daily`) | `refit.house2.daily@wattprint.local` |
| Khách xem (viewer) | không có mật khẩu: `POST /api/v1/demo/homes/2/guest/mobile` tạo khách sống một ngày và trả token (dashboard dùng `/guest`, kèm bí mật của client web) |
| Quản trị app (realm `wattprint`, role `admin`) | `admin` / `WATTPRINT_ADMIN_PASSWORD` = `Demo-Admin-2026!` |
| Console Keycloak (realm `master`) | `admin` / `KEYCLOAK_ADMIN_PASSWORD` = `demo-keycloak-admin-pw` |

Chưa có trong demo một lệnh: chat Wappi và câu hỏi dữ liệu tự do (cần `OPENROUTER_API_KEY` và `TEXT2SQL_CONNECTION_ID` in ra bởi `docker compose logs analytics-setup`), thời tiết hiện tại (`OPENWEATHER_API_KEY`), đăng nhập Google (khóa giả trong `.env.example`), các nhà 5, 101, 200 (CSV không nằm trong git). Dashboard là repo `wattprint-nextjs`, chạy riêng.

## Kiến trúc

Năm service: account, energy (`services/core`), copilot, notification và text2sql (`services/text2sql`). Envoy là cổng vào duy nhất, RabbitMQ chở sự kiện, mỗi service một cơ sở dữ liệu.
Chi tiết: [docs/system/architecture/README.md](docs/system/architecture/README.md); thiết kế: [docs/system/architecture/target.md](docs/system/architecture/target.md); đối chiếu đề môn SOA: [docs/course/soa/README.md](docs/course/soa/README.md).

![Web và app gọi Envoy; Envoy kiểm JWT, hỏi account về quyền rồi định tuyến tới account, energy, copilot, notification; copilot gọi energy và text2sql; RabbitMQ chở sự kiện; mỗi service có database riêng](docs/system/diagrams/target-architecture.svg)

| Dịch vụ | Công nghệ | Cổng | Vai trò |
|---|---|---|---|
| `envoy` | Envoy 1.34 | 21093 | Cổng vào duy nhất: kiểm JWT, tra quyền theo nhà (`ext_authz` gọi `/internal/authz` của account), timeout theo route, breaker, `X-Request-Id`. Cấu hình `envoy/envoy.yaml` |
| `api` | FastAPI, SQLAlchemy 2 async, Alembic (`services/core`) | không mở ra ngoài | Service energy; OpenAPI không qua envoy (envoy trả 404 cho `/docs`, `/redoc`, `/openapi.json`): xuất bằng `services/core/scripts/export_openapi.py` |
| `account` | FastAPI (`services/account`) | không mở ra ngoài | Người dùng, đồng ý, thành viên, khách demo, saga xóa tài khoản |
| `copilot` | FastAPI (`services/copilot`) | không mở ra ngoài | Wappi |
| `text2sql` | FastAPI, LangGraph (`services/text2sql`) | 21101 (loopback, quản trị) | Câu hỏi dữ liệu tự do trên bản đọc riêng; copilot gọi `http://text2sql:11093` |
| `text2sql-worker` | `text2sql_service.worker` | không | Index ngữ nghĩa và kéo bản đọc |
| `text2sql-db` | PostgreSQL 18 | 11105 (trong mạng compose) | Cơ sở dữ liệu riêng của text2sql |
| `qdrant` | Qdrant 1.20 | không | Vector ngữ nghĩa của text2sql |
| `rabbitmq` | RabbitMQ 4 | 21100 (giao diện, loopback) | Sự kiện giữa các service |
| `notification` | FastAPI, SQLAlchemy 2 async, Alembic (`services/notification`) | không mở ra ngoài | Tùy chọn thông báo (`/users/me/preferences`), mã thiết bị, danh sách và trạng thái đọc (`/notifications`, `/notifications/devices`, `/notifications/{id}/read`, `/notifications/read-all`); envoy chuyển các route này sang đây. Service nhận sự kiện từ RabbitMQ rồi gửi email, thông báo đẩy FCM HTTP v1 và tin Telegram cho người bảo trì (hai pha, `docs/system/architecture/target.md` mục 7.1). Image riêng `services/notification/Dockerfile` |
| `notification-db` | PostgreSQL 18 | 11098 (trong mạng compose) | Cơ sở dữ liệu riêng của notification, migrate bằng `alembic -c services/notification/alembic.ini` |
| `account-db` | PostgreSQL 18 | 21112 (loopback) | Cơ sở dữ liệu riêng của account; container account tự chạy `alembic upgrade head` (`services/account/alembic`) |
| `copilot-db` | PostgreSQL 18 + pgvector | 21113 (loopback) | Cơ sở dữ liệu riêng của copilot; container copilot tự chạy `alembic upgrade head` (`services/copilot/alembic`) |
| `db` | TimescaleDB 2.31 trên PostgreSQL 18, pgvector | 21096 | Cơ sở dữ liệu của energy |
| `keycloak` + `keycloak-db` | Keycloak 26.4.7 và Postgres riêng | 21095 | Đăng nhập, người dùng, vai trò. Realm `wattprint` được nạp từ `keycloak/realm/` ở lần chạy đầu |
| `mailpit` | Mailpit | 21099 | Hộp thư thử: thư xác nhận, đặt lại mật khẩu, cảnh báo |
| `replay` | `scripts.replay_refit` | không | Phát lại dữ liệu CSV của các nhà demo như công tơ thật, mỗi 5 giây |
| `insight` | `app.modules.insight.worker` | không | Hóa đơn, dự báo, cảnh báo, kế hoạch. Mỗi việc chạy theo nhịp riêng và có khóa advisory để chỉ một bản chạy |
| `nilm` | `app.modules.nilm.worker`, PyTorch CPU | không | Tách điện từng thiết bị từ công tơ tổng |

Envoy phục vụ 84 thao tác nghiệp vụ. Web dùng Next.js App Router và React. Android dùng Expo SDK 58, React Native 0.88.2, React 19.3 và Hermes. Expo Router tổ chức màn hình, `expo-auth-session` mở Keycloak PKCE, `expo-notifications` nhận FCM và `expo-audio` thu và phát giọng nói. `account` cung cấp cài đặt tài khoản cho web và Android qua Keycloak Admin API. `notification` gửi thư cho web và thông báo FCM cho Android, đồng thời lưu danh sách thông báo và trạng thái đọc trong app.

### Đường đi của dữ liệu

![Số đo và ước tính NILM vào bảng gốc qua hàm nạp, xếp tầng aggregate 1m, 1h, 1d; màn hình đọc aggregate, chỉ điểm mới nhất và luồng SSE đọc thẳng bảng gốc](docs/system/diagrams/db-write-read-path.svg)

Dữ liệu đo vào bảng `tb_reading` (hypertable của TimescaleDB) duy nhất qua `ops.ingest_readings`. Worker `nilm` đọc `tb_reading`, không bao giờ sửa nó, và ghi `tb_device_estimate`.
Các màn hình và worker `insight` đọc các bảng tổng hợp liên tục `reading_1m`, `reading_1h`, `reading_1d` và `device_estimate_1m`, `device_estimate_1h`, `device_estimate_1d`. API chỉ đọc `tb_reading` thô cho giá trị mới nhất và luồng `/energy/stream`
(`services/core/app/modules/energy/services/meter.py`).

### Trợ lý Wappi

`POST /api/v1/copilot/chat` trả luồng SSE với các sự kiện `meta`, `step`, `token`, `done`, `error`, cùng `action_proposal` và `ui_command` khi client gửi `capabilities: ["actions_v1"]` (`services/copilot/copilot_service/services/chat.py`). Hành động ghi chạy theo cơ chế đề xuất rồi xác nhận qua `POST /api/v1/copilot/actions/{action_id}/{confirm,cancel,undo}` và lưu trong bảng `ai.ai_action`; `GET /api/v1/copilot/actions/{action_id}/events` trả một sự kiện `action_result` khi hành động hết chạy (`services/copilot/copilot_service/services/actions.py`). Khi watch tiền điện nổ, Wappi tự chuẩn bị một thẻ chờ xác nhận trong hội thoại mới và đẩy push (`services/copilot/copilot_service/services/proactive.py`). Kiến trúc và các quyết định thiết kế nằm ở [docs/system/architecture/wappi-actions.md](docs/system/architecture/wappi-actions.md).

- **Công cụ trước, mô hình sau**: mọi con số đến từ 19 công cụ xác định của energy (`services/copilot/copilot_service/energy_tool_specs.json`: `devices_breakdown`, `current_bill`, `bill_forecast`, `bill_history`, `device_forecast`, `explain_usage`, `compare_periods`, `weather`, `cohort`, `alerts`, `standby`, `propose_plan`, `plan_progress`, `start_plan`, `stop_plan`, `alert_feedback`, `create_watch`, `list_watches`, `cancel_watch`), 2 công cụ nội bộ của copilot (`query_data`, `search_documents`), cùng 4 công cụ thao tác và giao diện (`navigate`, `set_theme`, `set_language`, `set_notification_preference`) khi client khai báo `actions_v1`. Mô hình chỉ lập kế hoạch và diễn đạt.
- **Vòng lặp**: tối đa 4 lần gọi công cụ, rồi một lượt trả lời không có công cụ. Lịch sử giữ 12 tin nhắn, kết quả công cụ cắt ở 6.000 ký tự.
- **Nhà cung cấp LLM** theo thứ tự `COPILOT_LLM_ORDER` (mặc định `openrouter`, tên lạ bị bỏ qua): nhà cung cấp lỗi cứng được nghỉ 60 giây; lỗi trước chữ đầu tiên thì chuyển sang nhà tiếp theo.
- **An toàn**: dữ liệu cá nhân (email, thẻ, CCCD, số điện thoại, số tài khoản) trong câu hỏi gõ vào được thay bằng nhãn theo mẫu trước khi lưu hay gửi (`services/copilot/copilot_service/services/privacy.py`; không áp cho âm thanh gốc, không nhận ra tên và địa chỉ, câu trả lời cũ và kết quả công cụ gửi lại không che); regex chặn prompt injection chạy trước, Llama Guard (`COPILOT_GUARD_MODEL`) chạy song song với lượt LLM đầu và không chữ nào hiện ra trước khi guard trả lời (`services/copilot/copilot_service/services/guard.py`). Công cụ chỉ đọc nhà đang hỏi.
- **Câu hỏi dữ liệu tự do** (`query_data`): gửi dịch vụ text2sql một claim ký (nhà, mức chi tiết, hạn 5 phút) cùng `X-Service-Key`. text2sql không chạm database nào ở đây: nó trả lời từ bản đọc riêng, kéo qua `GET /internal/export/{dataset}`; số theo giờ chỉ khi nhà đặt "theo giờ" (`ai_detail`, mặc định `COPILOT_AI_DETAIL_DEFAULT=daily`). View `copilot_ro` ở đây chỉ còn phục vụ SQL của theo dõi tùy chỉnh.
- **Đồng ý và gửi ra ngoài**: lời gọi tới OpenRouter, OpenWeather, Telegram, text2sql đi qua `libs/wattprint_common/wattprint_common/outbound.py` (ghi `tb_outbound_log`, không ghi nội dung); email và FCM cho cảnh báo và tổng kết tuần, cùng Telegram vận hành, do `notification` gửi và tự ghi nhật ký (`account` ghép nhật ký các service tại `/users/me/outbound`); đăng nhập và mail tài khoản của Keycloak/Google không ghi. Lời gọi OpenRouter yêu cầu không lưu, không huấn luyện. Giọng nói cũng chạy qua OpenRouter, kèm `provider: {zdr: true, data_collection: "deny"}`. Một đồng ý `wappi` phủ cả chat và giọng nói (các route kiểm `wappi`; `voice` còn trong bảng và API đồng ý nhưng không route nào kiểm), cùng `email` (`/users/me/consents`; phiên bản `2026-12-02`; chặn khi `CONSENT_ENFORCED=true`, đang bật trên prod; mặc định tắt); người dùng xem 30 ngày nhật ký ở `/users/me/outbound`, hệ thống giữ 90 ngày.
- **Xóa lịch sử**: `DELETE /homes/current/history?before=YYYY-MM-DD` (chủ nhà, không áp cho nhà demo), `DELETE /copilot/conversations` (trò chuyện của người gọi).
- **Quyền riêng tư**: thời hạn theo bậc đã áp ngày 28/11/2026 (số thô 30 ngày, phút 90, giờ 400, ngày 800, lượt bật/tắt 90); việc dọn hằng đêm cho bảng thường bật bằng `RETENTION_TIERS=true` (đang bật trên prod, mặc định tắt). Hiện trạng và giới hạn: [docs/eval/legal/privacy.md](docs/eval/legal/privacy.md).
- **Hỏi đáp văn bản pháp luật** (`search_documents`): tìm kết hợp từ khóa và vector trong `tb_chunk` (embedding `baai/bge-m3` qua OpenRouter), luôn ưu tiên biểu giá mới nhất. Chi tiết: `docs/eval/wappi/rag.md`. Nạp văn bản: `services/copilot/scripts/ingest_documents.py` (chạy trong container `copilot`) từ `docs/eval/legal/sources/`.
- Mỗi câu trả lời mang một mức nguồn gốc số liệu (`measured`, `document`, `estimated`, `inferred`) để giao diện hiện nhãn "Đo trực tiếp", "Theo văn bản", "Ước tính", "Suy luận bối cảnh". Đánh giá chất lượng: `docs/eval/wappi/eval.md`.

### Mô-đun

`services/core/app/modules/` có tám mô-đun (`home`, `energy`, `billing`, `expect`, `insight`, `tools`, `nilm`, `ops`); mô-đun này chỉ import mô-đun khác qua `api.py` của nó (`services/core/scripts/check_boundaries.py` kiểm tra). Vai trò và phụ thuộc: [services/core/app/modules/README.md](services/core/app/modules/README.md). Code dùng chung giữa các service: `libs/wattprint_common`.

### Cơ sở dữ liệu

Phần này nói về database `db` của energy; account, copilot, notification, text2sql có cây alembic riêng trong `services/<tên>/alembic`.

- Extension: `timescaledb`, `vector`, `unaccent`, `pg_trgm`. Schema: `public` (nghiệp vụ), `ai` (dữ liệu tham chiếu; bản cũ của bảng hội thoại chưa xóa), `etl` (mốc nạp dữ liệu), `copilot_ro` (view chỉ đọc cho Wappi).
- Hypertable `tb_reading`, `tb_device_estimate`, `tb_device_cycle`; bảng tổng hợp liên tục nói ở trên.
- Role: `wattprint_app`, `wattprint_ingest`, `wattprint_copilot_ro` (`statement_timeout` 5 giây), `wattprint_ai` (chỉ đọc dữ liệu tham chiếu). Thiết kế: [docs/system/database/design.md](docs/system/database/design.md).
- Migration viết tay (hypertable, bảng tổng hợp, quyền và view cần DDL tường minh): 3 revision nền ở `services/core/alembic/versions/` và các revision còn lại ở `services/core/alembic/versions/{public,ai,updates}`, cùng một chuỗi, một head. Đếm: `find services/core/alembic/versions -name "*.py" | wc -l`.

## Cài đặt và chạy

### Yêu cầu

Docker với Compose v2; [uv](https://docs.astral.sh/uv/) và Python 3.14 (để chạy script nạp dữ liệu và lint trên máy). Cần 8 GB RAM trống.

### Các bước

```bash
cp .env.example .env
```

Bước này chỉ cần khi đổi giá trị: `docker-compose.yml` đã mang sẵn giá trị demo của `.env.example`, nên thiếu `.env` hay để trống một biến thì compose dùng giá trị demo. Đặt giá trị thật ở đây (server thì chạy thêm `-f docker-compose.prod.yml`, bắt buộc đặt mọi bí mật: [deploy.md](docs/system/deploy.md#bản-server-docker-composeprodyml)):

| Biến | Giá trị |
|---|---|
| `POSTGRES_USER`, `POSTGRES_DB`, `POSTGRES_PASSWORD` | Tài khoản và mật khẩu cơ sở dữ liệu ứng dụng |
| `KEYCLOAK_ADMIN_PASSWORD`, `KEYCLOAK_DB_PASSWORD` | Mật khẩu quản trị Keycloak và cơ sở dữ liệu của nó |
| `WATTPRINT_ADMIN_PASSWORD` | Mật khẩu người dùng `admin` của realm: từ 12 ký tự, có chữ hoa, chữ thường, số và ký tự đặc biệt (chính sách của realm) |
| `WATTPRINT_WEB_CLIENT_SECRET` | Bí mật của client `wattprint-web`, từ 32 ký tự: `openssl rand -hex 32`. Dashboard dùng cùng giá trị |
| `DEMO_ADMIN_CLIENT_SECRET` | Một chuỗi ngẫu nhiên dài; tài khoản dịch vụ tạo và xóa khách demo |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Bắt buộc không rỗng. Không dùng Google thì điền giá trị bất kỳ |
| `APP_DB_PASSWORD`, `INGEST_DB_PASSWORD`, `COPILOT_DB_PASSWORD`, `AI_DB_PASSWORD` | Mật khẩu các role cơ sở dữ liệu ít quyền (để trống thì role bị khóa đăng nhập) |
| `DEMO_PASSWORD` | Mật khẩu các tài khoản demo (chính sách như `WATTPRINT_ADMIN_PASSWORD`) |
| `NOTIFICATION_DB_PASSWORD`, `ACCOUNT_DB_PASSWORD`, `COPILOT_SERVICE_DB_PASSWORD` | Mật khẩu ba cơ sở dữ liệu của notification, account, copilot |
| `NOTIFICATION_APP_PASSWORD`, `ACCOUNT_APP_PASSWORD`, `COPILOT_APP_PASSWORD`, `TEXT2SQL_APP_PASSWORD` | Mật khẩu role `*_app` mà bốn service chạy bằng (chỉ đọc ghi dòng, không đổi schema); migration lúc khởi động chạy bằng role chủ sở hữu và tạo role này |
| `TEXT2SQL_DB_PASSWORD`, `ANALYTICS_RO_PASSWORD`, `CONNECTION_ENCRYPTION_KEY` | Mật khẩu database text2sql, role đọc bản sao, và khóa Fernet mã hóa URI nguồn (cách tạo: `.env.example`) |
| `TEXT2SQL_SERVICE_KEY` | Bắt buộc; ký claim và qua kiểm API của text2sql (`openssl rand -hex 32`) |
| `GATEWAY_KEY`, `INTERNAL_SERVICE_KEY` | Khóa gateway và khóa gọi nội bộ giữa service |
| `OPENROUTER_API_KEY`, `OPENWEATHER_API_KEY` | Tùy chọn. Không có khóa thì chat Wappi và thời tiết trả 503, các phần khác vẫn chạy. Giọng nói (OpenRouter: STT `microsoft/mai-transcribe-2.5`, TTS `microsoft/mai-voice-2.1-flash`, dự phòng `elevenlabs/eleven-flash-v2.5` khi MAI không đọc được câu đầu; `/copilot/voice/transcribe`, `/copilot/voice/speak`, `/copilot/voice/classify-reply`, `/copilot/messages/{id}/speech`) trả 503 `voice_unavailable` khi không có khóa; bản đọc đã lưu vẫn phát. Hạn mức 60 lượt/phút mỗi người cho cả bốn route (`VOICE_PER_MINUTE`) |

```bash
docker compose up --build -d
```

Image `api` chạy `alembic upgrade head` trước khi khởi động uvicorn (compose dev thêm `--reload`). `account`, `copilot`, `notification`, `text2sql`, `text2sql-worker` không gắn mã nguồn: sửa mã của chúng thì `docker compose up -d --build <tên>`. Kiểm tra: http://localhost:21093/api/v1/health (qua Envoy; `/docs`, `/redoc`, `/openapi.json` bị Envoy trả 404, `envoy.yaml:152`) và http://localhost:21095 (Keycloak, người dùng `admin`).

### Nạp nhà demo

Cần `dataset/CLEAN_House<n>.csv` (REFIT đã làm sạch; không nằm trong git, xem `docs/eval/nilm/datasets.md`; `services/core/scripts/unpack_dataset.py` giải nén `dataset/archive.zip` chứa nhà 2), các mô hình ở `dataset/models/nilm/` và `DEMO_PASSWORD`:

```bash
(cd services/core && uv run python -m scripts.seed_demo_homes)   # các nhà trong services/core/scripts/demo_homes.toml, mỗi nhà một năm dữ liệu
docker compose up -d replay nilm           # công tơ chạy tiếp, ước tính thiết bị theo sau khoảng 1 phút
```

Script ghi hay đọc bảng của account, copilot đòi `ACCOUNT_DATABASE_URL`, `COPILOT_SERVICE_DATABASE_URL` và dừng nếu thiếu (`seed_demo_homes` tự dựng URL account từ `ACCOUNT_DB_PASSWORD` trong `.env`; `seed_demo_plans`, `eval_wappi`, `wappi_eval` nhận qua `-e`).

Chỉ một `replay` chạy cùng lúc (bản thứ hai thoát ngay). Chạy lại sau khi sửa mã: `docker compose restart replay`.
Mỗi nhà có một mô hình riêng (`tb_nilm_model`). Việc nạp cần Internet để lấy thời tiết lịch sử (Open-Meteo).

### Dữ liệu mô phỏng cho danh sách dài

Hai script tạo dữ liệu **mô phỏng** (không phải dữ liệu đo), mỗi service ghi vào database của mình. Chạy lại không nhân đôi; `--purge` xóa đúng phần đã tạo. Không tạo thiết bị giả.

```bash
# Cảnh báo (energy): 240 dòng, khóa dedup_key bắt đầu bằng `sim:`, tất cả `resolved` (detector tự giải quyết hàng open/ack); mặc định nhà "REFIT House 5"
docker compose exec -T api sh -c 'cd services/core && python -m scripts.seed_alerts_demo [--home <uuid>] [--count 240]'
docker compose exec -T api sh -c 'cd services/core && python -m scripts.seed_alerts_demo --purge'

# Lịch sử chat Wappi (copilot): 12 cuộc hội thoại, 240 tin nhắn, tiêu đề bắt đầu bằng `[sim] `
docker compose cp services/copilot/scripts/seed_chat_demo.py copilot:/code/services/copilot/scripts/
docker compose exec -T copilot python -m scripts.seed_chat_demo --home <uuid> --user <uuid>
docker compose exec -T copilot python -m scripts.seed_chat_demo --purge --home <uuid> --user <uuid>
```

Demo hàng đợi chết (RabbitMQ): `docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'` đẩy một thông điệp hỏng vào hàng đợi `core.energy.member`, in từng lần giao (6 lần), độ sâu `core.energy.member.dlq`, rồi phát lại bằng `scripts.replay_dlq`. `--cleanup` dọn thông điệp demo còn sót.

### Thời hạn lưu theo bậc

`alembic upgrade head` chỉ đặt thời hạn cũ (400 ngày cho số thô); migration cố ý không xóa dữ liệu khi container
khởi động. Database mới chạy thêm một lần, sau khi nạp nhà demo (xóa rồi không lấy lại được):

```bash
docker compose exec -T api python -m scripts.apply_retention           # xem trước, chỉ đọc
docker compose exec -T api python -m scripts.apply_retention --apply   # thô 30 ngày, phút 90, giờ 400, ngày 800
```

Dọn hằng đêm cho bảng thường (cảnh báo, kết quả công cụ...) bật riêng bằng `RETENTION_TIERS=true`.

### Wappi

Điền khóa vào `.env` rồi `docker compose up -d api insight copilot`. Câu hỏi dữ liệu tự do cần `TEXT2SQL_EXPORT_KEY` (khác `TEXT2SQL_SERVICE_KEY`, mở `/internal/export` cho text2sql kéo bản đọc) và thiết lập một lần:

```bash
docker compose exec text2sql python -m text2sql_service.analytics_setup   # in TEXT2SQL_CONNECTION_ID, ghi vào .env
docker compose up -d api copilot
```

## Kiểm thử, lint và CI

```bash
docker compose exec -T api pytest -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py   # dùng <db>_test, không đụng dữ liệu dev; hai file bỏ qua cần sklearn, image api không có
uv run ruff check services libs tests
uv run ruff format --check services libs tests
uv run python services/core/scripts/check_boundaries.py                              # ranh giới mô-đun
uv run python services/core/scripts/check_ownership.py                              # FK, SQL, import chéo service (phải bằng 0)
```

`.github/workflows/ci.yml` chạy bốn lệnh kiểm (ruff check, ruff format, ranh giới, sở hữu dữ liệu) một job `test` chạy pytest trên container TimescaleDB, và một job `text2sql` (PostgreSQL 18, Qdrant), trên mỗi push và pull request. Cục bộ vẫn chạy bộ test trong container `api`; test text2sql chạy bằng `uv run --group text2sql pytest services/text2sql/tests`. Lưu ý: `services/core/alembic/versions/**` không được format lại.

## Cấu trúc thư mục

```
services/{account,copilot,notification,text2sql}/   bốn service còn lại, mỗi thư mục có Dockerfile, alembic, tests
libs/wattprint_common/   lỗi, ServiceClient, outbox/inbox, danh tính gateway
envoy/envoy.yaml     gateway
services/core/app/
  main.py            điểm vào, gắn router của từng mô-đun dưới /api/v1
  config.py          cấu hình từ biến môi trường
  database.py        engine async, session, Base
  dependencies.py    dependency dùng chung (phiên cơ sở dữ liệu)
  modules/<tên>/     models, schemas, services, routes, api.py (phần mô-đun khác được import)
  models/            bảng dùng chung của core: events (outbox, inbox), privacy (tb_outbound_log), idempotency
  ml/nilm/           mã suy luận NILM (mô hình GRU, NILMFormer)
  routers/           health
  common/            erase, heartbeat, membership dùng chung trong core
  consumers.py       người nhận sự kiện RabbitMQ của energy
services/core/alembic/             migration viết tay (3 revision nền ở gốc, versions/public, ai, updates)
keycloak/realm/      realm xuất sẵn, nạp ở lần chạy đầu
keycloak/providers/  jar giao diện đăng nhập, build từ wattprint-web, đã commit sẵn
services/core/scripts/             nạp demo, replay, đánh giá NILM và Wappi (xem services/core/scripts/README.md)
dataset/             mô hình NILM, mã huấn luyện, kết quả nghiên cứu; CSV thô không nằm trong git
docs/                thiết kế, đánh giá, nguồn văn bản pháp luật, sơ đồ (thư mục diagrams/ cạnh tài liệu)
services/core/tests/ + tests/contract/
```

Thêm mô-đun: thêm thư mục con trong `services/core/app/modules/`, `routes/__init__.py` xuất `router = APIRouter(prefix="/x", tags=["x"])`, thêm vào danh sách router ở `services/core/app/main.py`.

## Tài liệu

- [Triển khai lên server](docs/system/deploy.md), [mục lục tài liệu](docs/README.md), [kiến trúc](docs/system/architecture/README.md), và [báo cáo SOA](docs/course/soa/README.md).
- [Bàn giao workspace](https://github.com/daFoggo/wattprint-nextjs/blob/main/docs/handoff.md): các repo và cách chạy cùng nhau.
- [docs/eval/legal/privacy.md](docs/eval/legal/privacy.md): quyền riêng tư; kèm [bảng mối đe dọa](docs/eval/legal/privacy/threats.md) và [quy trình sự cố](docs/eval/legal/privacy/incident-72h.md).
- [docs/system/database/design.md](docs/system/database/design.md): thiết kế cơ sở dữ liệu hiện tại.
- [docs/system/auth/keycloak.md](docs/system/auth/keycloak.md): đăng nhập và phân quyền.
- [docs/eval/wappi/eval.md](docs/eval/wappi/eval.md), [docs/eval/wappi/rag.md](docs/eval/wappi/rag.md): đánh giá Wappi và tìm kiếm văn bản.
- [docs/eval/nilm/datasets.md](docs/eval/nilm/datasets.md), [docs/eval/nilm/eval.md](docs/eval/nilm/eval.md): dữ liệu và đánh giá NILM.
- [docs/eval/legal/basis.md](docs/eval/legal/basis.md): căn cứ pháp lý của biểu giá và VAT.
- Sơ đồ (`.html` nguồn kèm `.svg`) nằm trong thư mục sơ đồ cạnh tài liệu dùng nó, xem [mục lục](docs/README.md).

## Chi tiết kỹ thuật

### Auth flow (Keycloak)

- Sign-in is email + password on Keycloak's login page (the `wattprint` theme built in wattprint-web, sign-up with email
  verification and password reset enabled; mail goes to the SMTP of the realm, dev: Mailpit on http://localhost:21099), or Google
  (set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, redirect URI `http://localhost:21095/realms/wattprint/broker/google/endpoint`;
  compose requires both to be non-empty, any placeholder works if Google is not used). A new user gets the role `user`; give
  `admin` in the Keycloak console (http://localhost:21095, realm `wattprint`, Users > Role mapping). The seeded `admin` user has a
  password; the Keycloak console itself lives in the `master` realm.
- Realm `wattprint`: public client `wattprint-mobile` (authorization code + PKCE, redirect `wattprint://auth`, no direct
  grants), resource client `wattprint-api` (bearer only; its audience is added to access tokens by a mapper), realm roles
  `admin` and `user`, self-registration on, brute-force protection on.
- First start imports `keycloak/realm/wattprint-realm.json` (later starts skip it: edit realms in the console, or
  `docker compose rm -sfv keycloak keycloak-db` and delete the `wattprint_keycloak_pg18data` volume to re-import). It creates
  the user `admin` (email `admin@wattprint.local`, roles `admin`+`user`) with the password from `WATTPRINT_ADMIN_PASSWORD`
  (at least 12 characters, the realm's password policy).
- Sessions: access token 15 min; the refresh token lives as long as the Keycloak SSO session (idle 30 days, max 90 days;
  Keycloak's default is 30 min idle, which would sign the mobile app out after half an hour unused). Refresh-token rotation
  is on (`revokeRefreshToken=true`, `refreshTokenMaxReuse=0`, RFC 9700): see `docs/system/auth/keycloak.md`. Login and admin events are kept 7 days.
- The app signs users in with Keycloak and sends `Authorization: Bearer <access_token>`. Envoy (`jwt_authn`) verifies it with the
  realm's JWKS (RS256, `iss`, `aud=wattprint-api`, `exp`), then `/internal/authz` checks `typ` and `azp` in `KEYCLOAK_CLIENT_IDS` (default `wattprint-mobile,wattprint-web`) and answers with the `X-Account-Id` / `X-Home-*` headers the API trusts (only with `GATEWAY_KEY`). Without `TRUST_GATEWAY_HEADERS` (tests, a bare api) the API verifies the JWT itself as before. No Keycloak call per request.
- `tb_users` is a local profile with a UUIDv7 `id` (`uuidv7()` server default, `uuid.uuid7` in the ORM); the first valid request stores the token's external `sub` in
  `keycloak_sub`. Business tables use the local UUID for foreign keys. A v7 id reveals its creation time (`uuid_extract_timestamp`), so ids are not secrets. A user whose email already exists under
  another account gets 409. Roles come from `realm_access.roles`.
- `GET /api/v1/users/me` returns the profile and roles; `GET /api/v1/users` needs the `admin` role (403 otherwise).
- Issuer: `KEYCLOAK_ISSUER` must equal the URL clients use (`KEYCLOAK_PUBLIC_URL`); the API itself reaches Keycloak as
  `http://keycloak:11095` (`KEYCLOAK_JWKS_URL`). A phone with `adb reverse tcp:21095 tcp:21095` uses `localhost`. On a LAN phone set
  `KEYCLOAK_BIND=0.0.0.0`, `API_BIND=0.0.0.0` and both URLs to the LAN IP.
- Compose runs Keycloak in production mode (`start --import-realm`) with `KC_HTTP_ENABLED=true` and `KC_PROXY_HEADERS=xforwarded`: TLS is expected to end at a reverse proxy (the host nginx in production). Use a real hostname, TLS and a secret admin password outside local development.

The gateway serves no Swagger UI or OpenAPI (`/docs`, `/redoc`, `/openapi.json` answer 404, on purpose); read the schema with `services/core/scripts/export_openapi.py` and call the API with an access token taken from a login through the web dashboard.

#### Keycloak hardening

Known deviations from Keycloak/OAuth best practice, kept on purpose for development:

- Refresh-token rotation is on. Clients refresh single-flight (the web dashboard: in-process only, so several web instances
  need a shared lock or sticky sessions).
- Web sign-out is RP-initiated (redirect with `id_token_hint` + `post_logout_redirect_uri`).
- Local compose serves Keycloak over HTTP with `sslRequired=external`: production needs TLS, a real hostname, `sslRequired=all`, https redirect URIs and secrets from a secret store.
- Access tokens stay valid until `exp` (15 min) after logout; the API does not check revocation.

### Migrations and tests

Revisions are hand-written (not autogenerate), because hypertables, continuous aggregates, grants and
cross-schema views need explicit DDL. Put new public business objects in `services/core/alembic/versions/public/`, new AI
objects in `services/core/alembic/versions/ai/`, and changes to existing objects or the shared linear migration flow in
`services/core/alembic/versions/updates/`. The three folders and the three base revisions in `services/core/alembic/versions/` feed the same Alembic revision chain.

```bash
docker compose exec api alembic -c services/core/alembic.ini revision -m "initial module" --version-path services/core/alembic/versions/public
# Use --version-path services/core/alembic/versions/ai for AI schema revisions.
# Use --version-path services/core/alembic/versions/updates for changes to existing objects or shared flow.
docker compose exec api alembic -c services/core/alembic.ini upgrade head
docker compose exec api pytest
docker compose exec api ruff check services libs tests
```

Tests run inside the `api` container (database access). Token tests sign with a throwaway RSA key and stub the JWKS lookup, so Keycloak is not needed.
