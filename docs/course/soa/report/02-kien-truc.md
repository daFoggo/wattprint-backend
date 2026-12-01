# Chương 2. Thiết kế kiến trúc

Chương này trình bày kiến trúc đang chạy: sơ đồ một trang, bảng service, dữ liệu và trách nhiệm, lý do chia, công nghệ, thiết kế dữ liệu và cách các thành phần giao tiếp. Mọi câu đã đối chiếu với `docker-compose.yml`, `app/main.py`, các tệp `worker.py` và hệ thống đang chạy ngày 02/12/2026.

## 2.1 Sơ đồ kiến trúc một trang

![Web và app Expo đăng nhập qua Keycloak rồi gọi api; api kiểm tra token bằng JWKS, đọc ghi TimescaleDB dùng chung với ba tiến trình nền, gọi Text2SQL bằng token phạm vi và gọi dịch vụ ngoài. Envoy là phương án chưa triển khai](figures/arch-overview.svg)

*Hình 2.1. Kiến trúc WattPrint đang chạy. Khung nét đứt là phương án chưa có trong mã.*

Sơ đồ nói ba điều. Thứ nhất, trình duyệt và ứng dụng di động đi thẳng tới Keycloak để đăng nhập và thẳng tới api để lấy dữ liệu, không qua cổng nào ở giữa. Thứ hai, bốn tiến trình của backend (api, replay, insight, nilm) cùng đọc ghi một cơ sở dữ liệu. Thứ ba, chỉ Text2SQL là một dịch vụ tách hẳn mã nguồn, dữ liệu và vòng đời.

## 2.2 Các thành phần

Hệ thống có sáu thành phần chạy và một kho dữ liệu dùng chung. Bảng dưới mô tả từng thành phần theo ba cột đề bài yêu cầu: service, dữ liệu, trách nhiệm.

| Thành phần | Mã nguồn và tiến trình | Dữ liệu sở hữu | Trách nhiệm |
|---|---|---|---|
| api | `wattprint-fastapi`, `uvicorn app.main:app`, cổng 11093 | Ghi và đọc TimescaleDB: người dùng, nhà, thành viên, hội thoại Wappi, hóa đơn đã tính | Xác thực JWT, phân quyền theo nhà, 57 route REST và 2 luồng SSE, chạy `alembic upgrade head` khi khởi động, điều phối chat Wappi |
| replay | Cùng repo, `python -m scripts.replay_refit` | Ghi `tb_reading` qua `ops.ingest_readings` | Phát lại số đo REFIT của nhà demo mỗi 5 giây. Là "công tơ" duy nhất của hệ thống |
| insight | Cùng repo, `python -m app.modules.insight.worker` | Ghi `tb_bill`, `tb_alert`, `tb_watch`, `tb_forecast_snapshot`, `tb_expect_*`, `tb_cohort_stat` | 11 tác vụ định kỳ: hóa đơn, dự báo, mức kỳ vọng, cảnh báo, thư, dọn dữ liệu |
| nilm | Cùng repo, ảnh Docker có thêm torch CPU, `python -m app.modules.nilm.worker` | Ghi `tb_device_estimate`, `tb_inference_run` | Mỗi 60 giây tách công tơ tổng của từng nhà thành công suất theo thiết bị |
| db | `timescale/timescaledb:2.31.0-pg18`, cổng 11096 | Toàn bộ dữ liệu ứng dụng: 54 bảng, 3 hypertable, 6 continuous aggregate | Lưu trữ, tổng hợp chuỗi thời gian, nén, chính sách giữ dữ liệu |
| Keycloak | `quay.io/keycloak/keycloak:26.2` cùng `keycloak-db` (Postgres 18), cổng 11095 | Danh tính người dùng, client, phiên | Đăng nhập (mật khẩu, Google), phát token, tài khoản khách và xóa tài khoản qua API quản trị |
| wattprint-agent | Repo riêng `wattprint-agent`: backend, frontend, ingestion-worker, Postgres 17, Qdrant 1.20.1. Backend cổng 11101 | Siêu dữ liệu kết nối, từ điển dữ liệu, vector ngữ nghĩa trong Qdrant | Nhận câu hỏi tiếng Việt, sinh SQL, kiểm SQL, chạy SQL chỉ đọc trên view `copilot_ro`, trả bảng kết quả và biểu đồ |

Mailpit (`axllent/mailpit:v1.27.4`, cổng 11099) chỉ có ở môi trường phát triển để bắt thư xác nhận của Keycloak và thư cảnh báo.

![Bốn tiến trình backend dùng chung TimescaleDB. Keycloak có database riêng. Agent Text2SQL có Postgres và Qdrant riêng, đọc dữ liệu WattPrint qua view copilot_ro](figures/service-data.svg)

*Hình 2.2. Mỗi thành phần ghi vào kho dữ liệu nào. Ô màu cam là kho dữ liệu dùng chung.*

Mức độ đáp ứng yêu cầu "mỗi service có mã nguồn và dữ liệu riêng" như sau.

| Thành phần | Mã riêng | Dữ liệu riêng | Ghi chú |
|---|---|---|---|
| api, replay, insight, nilm | Một repo, một ảnh Docker (nilm thêm torch), chia mô-đun bên trong | Không. Cùng một database | Ba tiến trình nền không có API. Chúng giao tiếp với api qua bảng và điểm kiểm (checkpoint) trong database |
| Keycloak | Sản phẩm có sẵn, không phải mã của nhóm | Có, `keycloak-db` | Hạ tầng danh tính, không tính là service nghiệp vụ |
| wattprint-agent | Có, repo riêng | Có, Postgres 17 và Qdrant | Chỉ đọc dữ liệu WattPrint qua view, không ghi |

Kết quả trung thực: hệ thống có **hai khối** tách hẳn mã và dữ liệu (backend WattPrint và agent Text2SQL), cộng Keycloak là hạ tầng. Đề bài cho nhóm ba người yêu cầu ba service nghiệp vụ. Hệ thống chưa đạt đúng chữ của yêu cầu này, mục 6.2 ghi trạng thái "Một phần".

## 2.3 Mô-đun bên trong backend

Backend là một ứng dụng FastAPI chia mô-đun theo nghiệp vụ (modular monolith). Thư mục `app/modules/` có chín mô-đun.

| Mô-đun | Nghiệp vụ | Router đăng ký |
|---|---|---|
| auth | Người dùng, đồng ý, tài khoản khách, xóa tài khoản | Có (`users`, `demo`) |
| home | Nhà, thành viên, mã mời, quyền riêng tư | Có (`homes`) |
| energy | Số đo, tổng hợp, thiết bị, thời tiết, luồng SSE | Có (`energy`) |
| expect | Mô hình mức dùng kỳ vọng | Có (`expected`) |
| billing | Biểu giá, hóa đơn, dự báo | Có (`billing`) |
| insight | Cảnh báo, theo dõi, kế hoạch tiết kiệm, nhóm so sánh, worker | Có (`insights`) |
| copilot | Trợ lý Wappi, công cụ, hội thoại, bộ lọc | Có (`copilot`) |
| nilm | Mô hình tách điện năng, worker | Không có route |
| ops | Ghi số đo (`ingest_readings`, `ingest_estimates`), kịch bản demo | Router đăng ký nhưng rỗng |

Quy tắc ranh giới: một mô-đun chỉ import mô-đun khác qua tệp `api.py` của nó. Script `scripts/check_boundaries.py` kiểm quy tắc này và chạy trong CI (`.github/workflows/ci.yml`). Ranh giới này chỉ kiểm đường import. Một số cặp mô-đun import lẫn nhau bằng import trễ (`app/modules/home/services/members.py:137,149`). Đây là chỗ mô-đun chưa tách sạch, nhưng là điều kiện cần nếu sau này tách mô-đun thành service.

## 2.4 Vì sao chia như vậy

Nhóm chia theo **nhịp chạy và rủi ro**, không chia mỗi mô-đun thành một service.

| Quyết định | Lý do | Cái giá |
|---|---|---|
| Tách api khỏi ba tiến trình nền | api trả lời yêu cầu trong mili giây đến vài giây. Tách hóa đơn, cảnh báo và tách điện năng ra khỏi vòng yêu cầu để một lượt tính nặng không làm chậm người dùng. Mỗi tiến trình khởi động lại độc lập (`restart: unless-stopped`) | Cần khóa advisory để không chạy trùng, và giao tiếp qua database |
| Tách nilm thành ảnh Docker riêng | nilm cần torch CPU. Ảnh api không có torch nên nhỏ hơn (`Dockerfile`, tham số `WITH_NILM`) | Hai ảnh để xây và theo dõi phiên bản |
| Tách replay khỏi api | Trước đây replay chạy trong api, khởi động lại api làm ngừng số đo. Tiến trình riêng giữ số đo chạy khi api khởi động lại. Khóa trong database từ chối bản thứ hai (`docker-compose.yml:161-177`) | Một container thêm |
| Tách Text2SQL ra repo riêng | SQL do mô hình ngôn ngữ sinh là rủi ro lớn nhất của hệ thống. Cô lập nó có ba lợi ích: nó có vòng đời và bộ kiểm thử riêng (374 ca theo audit), một lỗi ở nó không làm sập api, và mọi truy cập dữ liệu của nó đi qua view `copilot_ro` với token phạm vi 5 phút | Thêm một lần gọi mạng, thêm một nơi phải bảo vệ (mục 6.4) |
| Dùng Keycloak thay vì tự viết đăng nhập | Mật khẩu, Google, quên mật khẩu, khóa tài khoản, xoay vòng refresh token đã có sẵn và đã được kiểm chứng. Nhóm chỉ kiểm token | Một thành phần nữa để vận hành. Keycloak phải chạy thì đăng nhập mới được |
| Một database dùng chung cho api, insight, nilm | Hóa đơn, Wappi và các màn hình đều cần nối chuỗi thời gian với dữ liệu quan hệ (nhà, thiết bị, biểu giá). Một instance cho phép nối bằng SQL, một nơi sao lưu, một nơi phân quyền, và kWh, đồng chỉ tính ở một chỗ (`docs/database/design.md`, mục "Vì sao một database") | Vi phạm "mỗi service có dữ liệu riêng". Thay đổi schema ảnh hưởng cả ba tiến trình. Đây là giới hạn đã biết |

Phương án thay thế đã cân nhắc và loại: InfluxDB cho chuỗi thời gian cộng PostgreSQL cho dữ liệu quan hệ (phép nối phải làm trong mã), Redis hoặc object storage cho dữ liệu lạnh (chưa cần).

Điều nhóm không làm: chia api thành năm service nhỏ (core, insight, copilot, nilm, text2sql) kèm năm database. Với ba sinh viên và một bộ dữ liệu chuỗi thời gian cần nối với dữ liệu quan hệ, cách chia đó tăng chi phí vận hành và độ trễ mà không giải quyết một vấn đề đo được. Nếu đề bài buộc chia, các đường cắt tự nhiên đã có sẵn: ranh giới `api.py` của mô-đun, và việc ba tiến trình nền chỉ giao tiếp với api qua bảng.

## 2.5 Công nghệ sử dụng

| Lớp | Công nghệ | Phiên bản (nguồn) | Vai trò |
|---|---|---|---|
| Ngôn ngữ, API | Python, FastAPI, Uvicorn | Python 3.14 (`Dockerfile`); FastAPI, Uvicorn theo `pyproject.toml` | Backend REST và SSE |
| Truy cập dữ liệu | SQLAlchemy bất đồng bộ, asyncpg, Alembic | `pyproject.toml` | ORM, kết nối, migration |
| Cơ sở dữ liệu | PostgreSQL 18, TimescaleDB 2.31.0, pgvector 0.8.1 | `docker-compose.yml:18`; `docs/database/design.md` | Chuỗi thời gian, aggregate liên tục, vector 1024 chiều cho tra cứu văn bản |
| Danh tính | Keycloak 26.2, OpenID Connect, PKCE | `docker-compose.yml:64` | Đăng nhập, JWT RS256 |
| Học máy | LightGBM, PyTorch CPU | `Dockerfile` | Mức dùng kỳ vọng, tách điện năng theo thiết bị |
| Mô hình ngôn ngữ | OpenRouter (API tương thích OpenAI), mô hình `openai/gpt-6-luna` mặc định, `meta-llama/llama-guard-4-12b` làm bộ lọc, `baai/bge-m3` làm embedding | `app/config.py:75-94` | Wappi, lọc an toàn, tra cứu văn bản |
| Text2SQL | FastAPI, Postgres 17, Qdrant 1.20.1, Next.js | `wattprint-agent/compose.yaml` | Sinh và chạy SQL chỉ đọc |
| Web | Next.js (App Router), React Server Components, Server Actions | Theo audit clients | Bảng điều khiển, trang giới thiệu |
| Di động | Expo, React Native | Theo audit clients | Ứng dụng khung, mới có đăng nhập và hồ sơ |
| Đóng gói | Docker, Docker Compose, uv | `Dockerfile` (uv 0.13.7) | Một ảnh dùng cho api, replay, insight |
| Kiểm thử, CI | pytest, ruff, GitHub Actions | `.github/workflows/ci.yml` | Chương 5 |

## 2.6 Thiết kế dữ liệu

Database có 54 bảng trong ba schema `public`, `ai`, `etl` (đếm bằng `pg_tables` ngày 02/12/2026, kể cả `alembic_version`), 3 hypertable và 6 continuous aggregate. Phiên bản schema hiện tại là `b7d3e1a9c625` và là head duy nhất.

| Hạng mục | Giá trị | Nguồn |
|---|---|---|
| Hypertable | `tb_reading` (chunk 1 ngày), `tb_device_estimate` (1 ngày), `tb_device_cycle` (30 ngày) | `docs/database/design.md` |
| Continuous aggregate | `reading_1m`, `reading_1h`, `reading_1d`, `device_estimate_1m`, `device_estimate_1h`, `device_estimate_1d` | `docs/database/design.md` |
| Khóa chính | UUID phiên bản 7 (`uuidv7()`), riêng `tb_scope_token.token` dùng UUID ngẫu nhiên vì là bearer token | `docs/database/design.md` |
| Thời gian | `timestamptz` UTC, ngày cắt theo `Asia/Ho_Chi_Minh` | `docs/database/design.md` |
| Role cơ sở dữ liệu | `wattprint_app`, `wattprint_ingest`, `wattprint_copilot_ro`, `wattprint_ai_user` | `alembic/versions/public/20261101_4d7b1e9a3c52_roles_and_copilot_views.py` |

![Mọi bảng nhà đều trỏ về tb_home: thành viên, lời mời, công tơ và thiết bị](figures/db-er-home-devices.svg)

*Hình 2.3. Nhà, thành viên, lời mời, công tơ và thiết bị.*

Số đo đi vào một đường duy nhất: hàm `ingest_readings` tra `series_id` từ (công tơ, kênh), nạp các dòng hợp lệ vào bảng tạm bằng COPY, rồi `INSERT ... ON CONFLICT (series_id, ts) DO NOTHING` và cập nhật điểm kiểm. Mỗi lần gọi ghi một dòng `tb_ingest_batch` với `rows_in = rows_new + rows_dup + rows_bad`, nên nạp lại cùng tệp không đổi dữ liệu (`app/modules/ops/services/ingest.py:47-60`). Đây là cơ chế chống trùng tương đương consumer idempotent, nhưng không có hàng đợi đứng trước.

![Số đo vào bảng gốc qua hàm nạp, xếp tầng aggregate 1m, 1h, 1d; màn hình đọc aggregate, chỉ điểm mới nhất và luồng SSE đọc thẳng bảng gốc](figures/db-write-read-path.svg)

*Hình 2.4. Đường ghi và đường đọc số đo.*

Màn hình đọc aggregate, không đọc bảng gốc. Có hai ngoại lệ trong `app/modules/energy/services/meter.py` (dòng 253 và 272): điểm mới nhất và luồng SSE `GET /energy/stream`, đọc `tb_reading` mỗi 3 giây. Mỗi kết nối SSE sống tối đa 10 phút.

## 2.7 Xác thực và phân quyền

Keycloak là máy chủ danh tính. Realm `wattprint` có bốn client.

| Client | Loại | Dùng bởi | Ghi chú |
|---|---|---|---|
| `wattprint-web` | Bí mật, PKCE S256 | Dashboard Next.js | Là client duy nhất bật Direct Access Grants, dùng cho tài khoản khách |
| `wattprint-mobile` | Công khai, PKCE S256 | Ứng dụng Expo | Chuyển hướng bằng lược đồ URL riêng |
| `wattprint-api` | Chỉ nhận bearer | FastAPI | Tên của nó là đối tượng nhận (audience) của token |
| `wattprint-demo-admin` | Tài khoản dịch vụ | FastAPI | Quyền `manage-users` và `view-users`, dùng để tạo và xóa tài khoản khách và xóa tài khoản thật |

![Đăng nhập PKCE: client gửi code_challenge, đổi mã lấy token ở Keycloak rồi gọi FastAPI, FastAPI kiểm token bằng JWKS](figures/keycloak-pkce-sequence.svg)

*Hình 2.5. Đăng nhập PKCE và kiểm token ở FastAPI.*

FastAPI kiểm token theo chuỗi sau, trong `app/modules/auth/services/token.py` và `app/modules/auth/dependencies.py`.

| Bước | Kiểm tra | Lỗi |
|---|---|---|
| 1 | Chữ ký RS256 theo khóa JWKS của Keycloak, `iss`, `aud` = `wattprint-api`, `exp`, `sub`, `typ` = `Bearer`, `azp` thuộc `KEYCLOAK_CLIENT_IDS` | 401 `invalid_credentials` |
| 2 | JWKS không lấy được | 503 `identity_provider_unavailable` |
| 3 | Tạo dòng `tb_users` ở yêu cầu hợp lệ đầu tiên (`provision_user`) | 409 `email_taken` nếu email thuộc `sub` khác |
| 4 | Người dùng bị vô hiệu | 403 `inactive_user` |
| 5 | Tra dòng `tb_home_member` để biết nhà, vai trò và mức chi tiết | 404 `home_not_found` nếu chưa có nhà |
| 6 | Thao tác ghi: vai trò `viewer` bị từ chối. Số liệu mịn: mức `daily` bị từ chối | 403 `home_read_only`, 403 `detail_restricted` |

Khóa JWKS được lưu bộ nhớ đệm tối đa 3600 giây (`PyJWKClient(..., cache_keys=True, lifespan=3600, timeout=5)`, `token.py:9`). Mỗi request lấy khóa có timeout 5 giây.

## 2.8 Tác vụ nền

Worker `insight` thức dậy mỗi 60 giây (`insight_poll_s`) và chạy tác vụ nào đến hạn. Mỗi tác vụ lấy khóa advisory `pg_try_advisory_lock` theo tên (`app/modules/insight/worker.py:17-18`), nên hai bản worker không chạy cùng tác vụ.

| Tác vụ | Chu kỳ | Việc làm |
|---|---|---|
| `bills` | 1 giờ | Tính hóa đơn cho kỳ đã kết thúc và kỳ đang chạy |
| `expect_train` | 24 giờ | Huấn luyện mô hình mức dùng kỳ vọng của nhà và thiết bị |
| `expect` | 1 giờ | Tính kWh kỳ vọng theo giờ |
| `forecasts` | 24 giờ | Chụp dự báo hóa đơn cuối kỳ |
| `cohorts` | 24 giờ | Thống kê nhóm nhà tương tự (cần ít nhất 10 nhà) |
| `alerts` | 5 phút | Chạy các bộ phát hiện bất thường |
| `watches` | 1 phút | Kiểm các ngưỡng người dùng đặt |
| `mail` | 1 phút | Gửi thư cảnh báo và thư tuần |
| `upkeep` | 1 giờ | Xóa token phạm vi, lệnh theo dõi, bản đọc và nhật ký gửi ra ngoài quá hạn |
| `cleanup` | 24 giờ | Xóa dữ liệu theo bậc thời hạn, chỉ khi `RETENTION_TIERS=true` |
| `nilm_lag` | 24 giờ | Báo Telegram cho người bảo trì khi NILM chậm hơn công tơ 20 ngày |

Worker `nilm` chạy vòng riêng: mỗi `nilm_poll_s` (60 giây) đọc công tơ chính của từng nhà, chạy mô hình, ghi `tb_device_estimate` và dời điểm kiểm trong cùng một giao dịch. Nhà lỗi bị lùi 60 giây, gấp đôi mỗi lần, tối đa 600 giây (`app/modules/nilm/worker.py:17,42`). Khóa advisory theo nhà nằm ở `app/modules/nilm/services/runner.py:26`.

## 2.9 Giao tiếp giữa các thành phần

| Từ | Tới | Giao thức | Kiểu | Xác thực | Địa chỉ lấy từ |
|---|---|---|---|---|---|
| Web, Expo | Keycloak | OIDC, PKCE | Đồng bộ | Không | Cấu hình client |
| Web, Expo | api | REST, JSON, SSE | Đồng bộ | Bearer JWT | `API_BASE_URL` của web |
| api | Keycloak | HTTP, JWKS | Đồng bộ, có bộ nhớ đệm | Không | `KEYCLOAK_JWKS_URL` |
| api | Keycloak quản trị | HTTP | Đồng bộ | `client_credentials` của `wattprint-demo-admin` | `app/config.py:107` (`token_url`) |
| api | Text2SQL | HTTP, SSE | Đồng bộ, stream | Tiêu đề `X-Service-Key` nếu có khóa | `TEXT2SQL_URL` |
| api | OpenRouter | HTTPS, SSE | Đồng bộ, stream | Bearer khóa API | `OPENROUTER_BASE_URL` |
| api | OpenWeather, Telegram | HTTPS | Đồng bộ | Khóa API | `OPENWEATHER_BASE_URL`, `TELEGRAM_API_URL` |
| Text2SQL | TimescaleDB | SQL qua kết nối riêng | Đồng bộ | Role `wattprint_copilot_ro` và token phạm vi | Kết nối đã đăng ký trong agent (`TEXT2SQL_CONNECTION_ID`) |
| replay, nilm, insight | TimescaleDB | SQL | Đồng bộ | `DATABASE_URL` | `DATABASE_URL` |
| replay, nilm | insight, api | Qua bảng và điểm kiểm | Bất đồng bộ qua dữ liệu | Không | Cùng database |
| nilm | Web | Sự kiện SSE `nilm.updated` phát qua api | Một chiều | Bearer JWT của người xem | Cùng database |

Không có hàng đợi thông điệp. Cơ chế bất đồng bộ duy nhất là giao tiếp qua dữ liệu: nilm ghi ước lượng và dời điểm kiểm, insight đọc ước lượng ở lượt chạy sau. Địa chỉ của mọi dịch vụ bên ngoài nằm ở `app/config.py`, và các địa chỉ này chỉ xuất hiện ở đó và ở `app/common/outbound.py` (kiểm bởi `tests/test_outbound.py`).

Mọi lời gọi ra ngoài đi qua `app/common/outbound.py`: kiểm đồng ý (khi mục đích cần), ghi một dòng `tb_outbound_log` (không ghi nội dung), rồi gửi bằng `client(party)`. Một điểm duy nhất giúp kiểm soát dữ liệu rời hệ thống và áp timeout nhất quán.

## 2.10 Luồng nhiều bước của trợ lý Wappi

Wappi là luồng nhiều bước chính của hệ thống. Chi tiết xử lý lỗi ở chương 4. Phần này mô tả thiết kế.

![Một lượt chat Wappi: api kiểm tra đồng ý, che dữ liệu cá nhân, hỏi LLM, lặp tối đa 4 lượt gọi công cụ, gọi Text2SQL khi dùng query_data, rồi stream SSE về web. Hai khung chú thích mô tả lỗi LLM và lỗi Text2SQL](figures/wappi-sequence.svg)

*Hình 2.6. Một lượt chat Wappi và cách xử lý lỗi.*

| Bước | Việc làm | Nguồn |
|---|---|---|
| 1 | Kiểm đồng ý (khi bật), che dữ liệu cá nhân, lưu câu hỏi, kiểm giới hạn 20 câu mỗi phút | `app/modules/copilot/services/conversations.py:30-55` |
| 2 | Bộ lọc an toàn (`llama-guard`, timeout 10 giây) chạy song song. Lỗi bộ lọc thì câu hỏi vẫn đi qua và ghi log | `app/modules/copilot/services/guard.py:45` |
| 3 | Gọi LLM kèm danh sách 17 công cụ. Lặp tối đa `MAX_ROUNDS = 4` lượt công cụ, lượt kế tiếp phải trả lời | `app/modules/copilot/services/chat.py:25,355-362` |
| 4 | Mỗi công cụ đọc dữ liệu của nhà đang hỏi. Công cụ `query_data` tạo một token phạm vi 5 phút, commit, rồi gọi Text2SQL | `app/modules/copilot/services/tools.py:809-850` |
| 5 | Lưu câu trả lời và từng lần gọi công cụ (SQL, đơn vị), ghi nhật ký gửi ra ngoài, stream về web bằng SSE | `app/modules/copilot/services/chat.py` |

17 công cụ (đếm bằng `len(TOOLS)` trong container api): `alerts`, `bill_forecast`, `bill_history`, `cancel_watch`, `cohort`, `compare_periods`, `create_watch`, `current_bill`, `device_forecast`, `devices_breakdown`, `explain_usage`, `list_watches`, `propose_plan`, `query_data`, `search_documents`, `standby`, `weather`.

## 2.11 Tổng hợp đánh đổi

| Đánh đổi | Được | Mất |
|---|---|---|
| Một repo, một database cho bốn tiến trình | Triển khai và kiểm thử đơn giản, nối dữ liệu bằng SQL, một nơi sao lưu | Không tách được dữ liệu theo service. Một migration ảnh hưởng mọi tiến trình |
| Giao tiếp qua dữ liệu thay vì hàng đợi | Không thêm thành phần. Ghi và dời điểm kiểm trong một giao dịch | Không có hàng đợi lỗi (DLQ), không có phân phối lại. Độ trễ bằng chu kỳ poll |
| Text2SQL tách repo | Cô lập SQL do mô hình sinh, vòng đời độc lập | Thêm một lần gọi mạng 120 giây tối đa, thêm một bề mặt cần bảo vệ |
| Không có gateway | Ít thành phần, ít độ trễ | Mỗi service tự kiểm JWT. Không có điểm vào duy nhất. Không có chính sách chung (giới hạn tốc độ, ID yêu cầu) |
| Không thử lại | Hành vi dự đoán được, không nhân đôi tác dụng phụ | Một lỗi thoáng qua của dịch vụ ngoài thành lỗi cho người dùng |
