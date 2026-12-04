# Chương 2. Thiết kế kiến trúc

Chương này trình bày kiến trúc đang chạy: sơ đồ một trang, năm service và dữ liệu của từng service, lý do chia, công nghệ, xác thực và thiết kế dữ liệu. Mọi câu đã đối chiếu với `docker-compose.yml`, `envoy/envoy.yaml` và mã của `services/*` ngày 04/12/2026. Cách các service gọi nhau, phát sự kiện và xóa tài khoản nằm ở chương 7 và 8.

## 2.1 Sơ đồ một trang

![Web và app gọi Envoy; Envoy kiểm JWT, hỏi account về quyền rồi định tuyến tới account, energy, copilot, notification; copilot gọi energy và text2sql; RabbitMQ chở sự kiện; mỗi service có database riêng](figures/target-architecture.svg)

*Hình 2.1. Năm service sau một gateway. Nguồn: [target-architecture.html](figures/target-architecture.html).*

Sơ đồ nói ba điều. Thứ nhất, Envoy là cổng duy nhất; các service chỉ `expose` cổng trong mạng compose. Thứ hai, mỗi service có database riêng và không có khóa ngoại hay câu SQL nào đi qua ranh giới. Thứ ba, hai đường liên lạc giữa service: HTTP đồng bộ khi cần câu trả lời ngay, RabbitMQ khi chỉ cần báo một việc đã xảy ra.

## 2.2 Năm service

| Service | Mã nguồn | Sở hữu | Database |
|---|---|---|---|
| account | `services/account` | Người dùng, đồng ý, thành viên, lời mời, khách demo, saga xóa tài khoản, `ext_authz` của gateway | `account-db` (Postgres 18) |
| energy | `services/core`: bốn process `api`, `insight`, `nilm`, `replay` | Nhà, công tơ, số đo, hóa đơn, dự báo, NILM, cảnh báo, công cụ dữ liệu của Wappi | `db` (TimescaleDB 2.31) |
| copilot | `services/copilot` | Chat Wappi, vòng lặp LLM, bộ lọc an toàn, hội thoại, kho tài liệu | `copilot-db` (pgvector) |
| notification | `services/notification` | Tùy chọn thông báo, hàng gửi, thư, Telegram | `notification-db` (Postgres 18) |
| text2sql | `services/text2sql`: `text2sql`, `text2sql-worker` | Sinh và chạy SQL cho câu hỏi tự do | `text2sql-db` (Postgres 18) và Qdrant |

Mỗi service có thư mục, Dockerfile, cây Alembic và bộ test riêng, chỉ import `wattprint_common` (thư viện dùng chung: `ServiceClient`, outbox, claim, nhận diện danh tính). Script `services/core/scripts/check_ownership.py` đếm điều còn chéo ranh giới và cho kết quả `{"fk": 0, "sql": 0, "import": 0}`; `check_boundaries.py` kiểm ranh giới mô-đun. Cả hai chạy trong CI.

Ngoài năm service: Envoy 1.34, RabbitMQ 4, Keycloak 26.2 cùng `keycloak-db`, và mailpit (SMTP thử, chỉ có ở môi trường phát triển).

## 2.3 Vì sao chia như vậy

Nhóm chia theo ranh giới dữ liệu và nhịp lỗi, không chia theo mô-đun cho đẹp. Căn cứ đầy đủ ở `docs/system/architecture/target.md` mục 1 và 3.

| Quyết định | Lý do | Cái giá |
|---|---|---|
| Tách account | Danh tính là dữ liệu mà gateway cần hỏi ở mỗi yêu cầu. Để một chỗ giữ thì quyền theo nhà được tính một lần | Account chết thì mọi route đăng nhập trả 503 (mục 7.5) |
| Giữ energy là một khối bốn process | NILM ghi ước tính, checkpoint và trạng thái chạy trong một giao dịch, và bốn mô-đun đọc ước tính. Tách ra là giao dịch phân tán trên dữ liệu khối lượng lớn | Một database và một cây migration cho cả bốn process |
| Tách copilot | Bảng riêng, phụ thuộc LLM ngoài. Lỗi hoặc chậm của LLM không được kéo theo số liệu | Số liệu phải lấy qua HTTP từ energy (15 công cụ) |
| Tách notification | SMTP chậm và lỗi không được giữ giao dịch của energy. Hàng gửi có trạng thái, thử lại, đánh dấu `DEAD` | Phải hỏi account người nhận, energy nội dung thư tuần |
| Giữ text2sql là service tách riêng, không qua Envoy | SQL do mô hình sinh là rủi ro lớn nhất. Cô lập nó cho vòng đời và test riêng, và nó chỉ đọc một bản sao | Thêm một lần gọi mạng, thêm một khóa phải bảo vệ |
| Dùng Keycloak | Mật khẩu, Google, khóa tài khoản, xoay refresh token đã có sẵn | Keycloak phải chạy thì đăng nhập mới được |

Phương án đã loại: viết lại sang Node và Express (không giải quyết bài toán nào), tách energy thành nilm, insight, billing (sao chép dữ liệu hai chiều), giữ ba service (không đủ ranh giới dữ liệu thật: 12 khóa ngoại và 14 câu SQL chéo nhóm theo kiểm kê ở `target.md`).

## 2.4 Công nghệ

| Lớp | Công nghệ | Nguồn |
|---|---|---|
| Service | Python 3.14, FastAPI, SQLAlchemy bất đồng bộ, asyncpg, Alembic | `pyproject.toml`, `services/*/Dockerfile` |
| Gateway | Envoy 1.34.1: `jwt_authn`, `ext_authz`, `local_ratelimit`, breaker theo cluster | `docker-compose.yml`, `envoy/envoy.yaml` |
| Database | PostgreSQL 18, TimescaleDB 2.31.0 (energy), pgvector (copilot), Qdrant 1.20.1 (text2sql) | `docker-compose.yml` |
| Sự kiện | RabbitMQ 4, queue quorum, exchange `wattprint.events` | `libs/wattprint_common/wattprint_common/events.py` |
| Danh tính | Keycloak 26.2, OpenID Connect, PKCE, JWT RS256 | `keycloak/realm/wattprint-realm.json` |
| Học máy | LightGBM, PyTorch CPU (chỉ ảnh `btl-wattprint-nilm`) | `services/core/Dockerfile` |
| Mô hình ngôn ngữ | OpenRouter; mặc định `openai/gpt-6-luna`, bộ lọc `meta-llama/llama-guard-4-12b`, embedding `baai/bge-m3` | `services/copilot/copilot_service/settings.py` |
| Đóng gói, CI | Docker Compose, uv, pytest, ruff, GitHub Actions | `.github/workflows/ci.yml` |

## 2.5 Xác thực và phân quyền

Keycloak là máy chủ danh tính; realm `wattprint` có các client sau.

| Client | Loại | Dùng bởi |
|---|---|---|
| `wattprint-web` | Có bí mật, PKCE S256 | Dashboard Next.js; bật Direct Access Grants cho tài khoản khách |
| `wattprint-mobile` | Công khai, PKCE S256 | Ứng dụng Expo |
| `wattprint-api` | Chỉ nhận bearer | Tên client là `aud` của token |
| `wattprint-demo-admin` | Tài khoản dịch vụ | Account, để tạo và xóa user qua API quản trị |

![Đăng nhập PKCE: client gửi code_challenge, đổi mã lấy token ở Keycloak rồi gọi Envoy, Envoy kiểm token bằng JWKS](figures/keycloak-pkce-sequence.svg)

*Hình 2.2. Đăng nhập PKCE và kiểm token ở Envoy.*

Envoy kiểm mọi yêu cầu theo chuỗi sau (chi tiết ở chương 7).

| Bước | Việc | Lỗi |
|---|---|---|
| 1 | `jwt_authn`: chữ ký theo JWKS của Keycloak (nhớ 1 giờ), `iss`, `aud` | 401 `invalid_credentials` |
| 2 | `ext_authz`: gọi `account /api/v1/internal/authz`. Account tạo dòng `tb_users` ở yêu cầu hợp lệ đầu tiên, tra `tb_home_member`, trả `X-Account-Id`, `X-Home-*`, `X-Consents`, `X-User-Roles` | 403 `inactive_user`, 409 `account_deleting`; account lỗi thì 503 |
| 3 | `router`: gắn `x-gateway-key`, chuyển tới service | |

Service chỉ tin các tiêu đề danh tính khi `x-gateway-key` khớp (`libs/wattprint_common/wattprint_common/identity.py`, so sánh bằng `hmac.compare_digest`). Mức quyền theo nhà (`role`, `detail`) đến từ tiêu đề, nên energy và copilot không cần database của account. Route `/api/v1/internal/*` không ra ngoài gateway: Envoy trả 404.

Hai khóa riêng cho text2sql. Copilot và energy ký một claim `{home_id, detail, exp}` bằng HMAC-SHA256, sống tối đa 300 giây (`libs/wattprint_common/wattprint_common/claims.py`), và gửi kèm `X-Service-Key`. Cả hai việc dùng `TEXT2SQL_SERVICE_KEY`. Text2sql đổi claim thành token mờ và chỉ thấy dòng của đúng nhà đó; `detail = daily` thì không thấy dữ liệu theo giờ. Việc kéo bản đọc dùng khóa khác, `TEXT2SQL_EXPORT_KEY`, chỉ mở `/internal/export` (`services/core/app/modules/tools/routes/export.py`).

## 2.6 Thiết kế dữ liệu

![Năm database: account-db, db của energy, copilot-db, notification-db, text2sql-db; không có khóa ngoại giữa chúng](figures/service-data.svg)

*Hình 2.3. Dữ liệu của từng service.*

| Service | Số bảng ORM | Ghi chú |
|---|---|---|
| account | 6 | Một revision Alembic (`20261203_7c4e2a91b6d3_initial.py`) |
| copilot | 6 | Một revision; vector 1024 chiều trong `tb_chunk` |
| notification | 2 | Một revision |
| text2sql | 26 | Một revision; thêm bản đọc `copilot_ro`, vector nằm ở Qdrant |
| energy | 40 | 64 revision. Gồm bản cũ của bảng account, notification (ví dụ `tb_user_preference`) chưa xóa, ghi ở `docs/debt.md` |

Số bảng đếm từ `__tablename__` trong mã ORM ngày 04/12/2026; chưa đếm trên database đang chạy. Bảng `tb_outbox` và `tb_processed_message` (từ `wattprint_common`) nằm ở service phát hoặc nhận sự kiện tương ứng.

Số đo của energy đi vào một đường: hàm `ingest_readings` (`services/core/app/modules/ops/services/ingest.py`) nạp bảng tạm bằng COPY rồi `INSERT ... ON CONFLICT (series_id, ts) DO NOTHING` và cập nhật điểm kiểm, nên nạp lại cùng tệp không đổi dữ liệu. Màn hình đọc aggregate liên tục `reading_1m`, `1h`, `1d`.

![Số đo vào bảng gốc qua hàm nạp, xếp tầng aggregate 1m, 1h, 1d; màn hình đọc aggregate, chỉ điểm mới nhất và luồng SSE đọc thẳng bảng gốc](figures/db-write-read-path.svg)

*Hình 2.4. Đường ghi và đường đọc số đo của energy.*

Hai ngoại lệ đọc thẳng `tb_reading`: điểm mới nhất và luồng SSE `/energy/stream`, hỏi mỗi 3 giây, sống tối đa 10 phút (`services/core/app/modules/energy/routes/dashboard.py`).

## 2.7 Tác vụ nền của energy

Worker `insight` kiểm mỗi 60 giây tác vụ nào đến hạn; mỗi tác vụ có khóa advisory để hai bản không chạy trùng.

| Tác vụ | Chu kỳ | Việc làm |
|---|---|---|
| `bills`, `forecasts` | 1 giờ, 24 giờ | Tính hóa đơn; chụp dự báo cuối kỳ |
| `expect_train`, `expect` | 24 giờ, 1 giờ | Huấn luyện và tính mức dùng kỳ vọng |
| `alerts`, `watches` | 5 phút, 1 phút | Phát hiện bất thường; kiểm lệnh theo dõi của người dùng |
| `cohorts` | 24 giờ | Thống kê nhóm nhà tương tự |
| `upkeep`, `cleanup` | 1 giờ, 24 giờ | Dọn token, nhật ký quá hạn; xóa theo bậc thời hạn nếu `RETENTION_TIERS=true` |
| `nilm_lag` | 24 giờ | Phát `energy.nilm.lagging` khi NILM chậm hơn công tơ 20 ngày |

Hai process còn lại không có API. `replay` phát CSV REFIT của nhà demo vào `tb_reading` mỗi 5 giây. `nilm` chạy mô hình trên công tơ chính và ghi `tb_device_estimate`; nhà lỗi lùi 60 giây, gấp đôi, tối đa 600 giây. Nguồn: `docs/system/architecture/README.md`, `services/core/app/modules/insight/worker.py`.
