# Chương 3. Thiết kế kiến trúc

Chương này trình bày kiến trúc tổng thể của WattPrint, cách phân rã thành năm dịch vụ độc lập kèm cơ sở dữ liệu riêng, vai trò của API Gateway Envoy, ngăn xếp công nghệ, mô hình triển khai bằng Docker Compose và bảng tổng hợp các quyết định thiết kế.

## 3.1. Sơ đồ kiến trúc tổng thể

Đáp ứng M2.

WattPrint tổ chức phần backend thành năm dịch vụ nghiệp vụ độc lập gồm `account`, `energy`, `copilot`, `notification` và `text2sql`. Bốn dịch vụ đầu tiếp nhận lưu lượng từ ứng dụng khách qua một điểm vào duy nhất là Envoy ở cổng `21093` (`docker-compose.yml:511-512`). Dịch vụ `text2sql` chỉ phục vụ lời gọi nội bộ từ `copilot` và `energy`, không đi qua Envoy; ở bản phát triển, cổng quản trị `21101` của `text2sql` chỉ mở trên địa chỉ loopback `127.0.0.1` (`docker-compose.yml:463-464`), còn ở bản triển khai server thì tắt hoàn toàn (`docker-compose.prod.yml:146`).

![Hình 3.1. Kiến trúc tổng thể năm dịch vụ sau Envoy và năm cơ sở dữ liệu riêng](img/ch03-kien-truc-tong-the.png)

*Hình 3.1. Kiến trúc tổng thể năm dịch vụ sau Envoy và năm cơ sở dữ liệu riêng.*

Luồng giao tiếp trong Hình 3.1 chia làm ba lớp rõ ràng:

- Lớp cổng vào và danh tính: ứng dụng web Next.js gọi API từ máy chủ (mô hình BFF) và ứng dụng di động Expo gọi trực tiếp tới Envoy. Envoy xác thực chữ ký JWT bằng khóa công khai JWKS lấy từ Keycloak, sau đó gọi `ext_authz` tới `account` để tra cứu quyền theo hộ gia đình trước khi định tuyến yêu cầu (`envoy/envoy.yaml:57-105`).
- Lớp giao tiếp đồng bộ nội bộ: các lời gọi HTTP giữa dịch vụ dùng thư viện dùng chung `ServiceClient` (`libs/wattprint_common/wattprint_common/http.py:30`) có timeout, thử lại có điều kiện, circuit breaker và bulkhead, xác thực bằng bốn khóa dịch vụ theo vai trò trong header `X-Service-Key` hoặc `x-gateway-key` (`docs/system/architecture/target.md:194-203`). Ngoại lệ có chủ ý là luồng SSE từ `copilot` sang `text2sql` dùng `httpx` stream trực tiếp (`services/copilot/copilot_service/services/tools.py:186`).
- Lớp sự kiện bất đồng bộ: các luồng phụ không đòi hỏi phản hồi tức thời đi qua RabbitMQ (exchange `wattprint.events`, hàng đợi quorum, tối đa 6 lần giao trước khi chuyển sang hàng đợi lỗi `.dlq`). Bên phát ghi bảng `tb_outbox` cùng giao dịch nghiệp vụ, bên nhận ghi bảng `tb_processed_message` để đảm bảo xử lý lũy đẳng (`libs/wattprint_common/wattprint_common/events.py:29,40,91,229`).

## 3.2. Phân rã dịch vụ, dữ liệu và trách nhiệm

Đáp ứng M2.

Đề bài yêu cầu nhóm 3 đến 4 thành viên xây dựng tối thiểu ba dịch vụ nghiệp vụ có mã nguồn và dữ liệu riêng (không tính API Gateway). WattPrint tách thành năm dịch vụ nghiệp vụ, mỗi dịch vụ nằm trong một thư mục riêng dưới `services/`, có tệp `Dockerfile` riêng, cây migration Alembic riêng và cơ sở dữ liệu riêng.

*Bảng 3.1. Bảng phân rã năm dịch vụ nghiệp vụ, dữ liệu sở hữu, tiến trình và số lượng endpoint.*

| Dịch vụ | Dữ liệu sở hữu (CSDL) | Trách nhiệm nghiệp vụ chính | Tiến trình chạy | Số route công khai (trừ `/health`) |
|---|---|---|---|---|
| `account` | `account-db` (PostgreSQL 18): `tb_users`, `tb_consent`, `tb_home_member`, `tb_home_invite`, `tb_deletion_saga`, `tb_guest_provision`, `tb_outbox` | Danh tính người dùng, quản lý đồng ý (`consent`), thành viên và mã mời, tạo và dọn khách demo, điều phối saga xóa tài khoản, trả quyết định `ext_authz` cho Envoy | `account` (FastAPI kèm vòng outbox, quét saga, quét khách demo trong lifespan) | 18 route OpenAPI (thêm 3 route `/internal`) |
| `energy` (`services/core`) | `db` (TimescaleDB trên PostgreSQL 18): `tb_home`, `tb_meter`, `tb_device`, `tb_reading`, `tb_device_estimate`, bảng tổng hợp `1h`/`1d`, hóa đơn, dự báo, `tb_alert`, `tb_watch`, `tb_savings_plan`, `tb_cohort_stat`, `tb_erased_home`, `tb_outbox`, `tb_processed_message`, `tb_idempotency` | Hồ sơ nhà, thu thập số đo, tách tải NILM, bảng điều khiển trực tiếp (REST và SSE), tính hóa đơn 6 bậc EVN, dự báo LightGBM, phát hiện bất thường, `watch`, kế hoạch tiết kiệm, thời tiết, xuất dữ liệu theo watermark cho `text2sql` | 4 tiến trình: `api`, `insight`, `nilm`, `replay` | 30 route OpenAPI |
| `copilot` | `copilot-db` (PostgreSQL 18 + pgvector): `ai_conversation`, `ai_message`, `ai_speech`, `ai_tool_call`, `tb_document`, `tb_chunk`, `tb_outbound_log`, `tb_outbox`, `tb_processed_message`, `tb_idempotency` | Hội thoại trợ lý Wappi (SSE), ẩn danh thông tin cá nhân, kiểm tra giới hạn 20 câu mỗi phút, gọi LLM (OpenRouter), tra cứu văn bản pháp luật (RAG), gọi công cụ dữ liệu của `energy` và `text2sql`, chấm điểm câu trả lời | `copilot` (FastAPI) | 10 route OpenAPI (3 route giọng nói qua OpenRouter) |
| `notification` | `notification-db` (PostgreSQL 18): `tb_preference`, `tb_notification`, `tb_outbound_log`, `tb_processed_message`, `tb_idempotency` | Tùy chọn nhận thông báo, nhận sự kiện cảnh báo và vận hành từ RabbitMQ, xếp hàng gửi hai pha có cơ chế thuê bản ghi (`lease`), kiểm tra đồng ý email lúc gửi, gửi SMTP và Telegram | `notification` (FastAPI kèm consumer RabbitMQ và vòng gửi trong lifespan) | 4 route OpenAPI |
| `text2sql` | `text2sql-db` (PostgreSQL 18, gồm schema `analytics`) và `qdrant` (vector DB) | Đồng bộ bản đọc dữ liệu tổng hợp từ `energy` theo watermark, quản lý từ điển dữ liệu, sinh và thực thi SQL an toàn dưới quyền chỉ đọc `analytics_ro` có lọc phạm vi theo hộ gia đình và mức chi tiết | 2 tiến trình: `text2sql` (API), `text2sql-worker` (đồng bộ và nạp dữ liệu) | 63 route OpenAPI (nội bộ, không qua Envoy) |

Tổng số route công khai đi qua Envoy không tính `/health` là 62 route (`18 + 30 + 10 + 4`), và `text2sql` cung cấp thêm 63 route nội bộ.

Chạy lại đếm số lượng endpoint từ các tệp OpenAPI đã xuất: `uv run python -c "import json, glob; [print(f, sum(1 for p,ms in json.load(open(f))['paths'].items() if not p.endswith('/health') for m in ms if m in {'get','post','put','patch','delete'})) for f in sorted(glob.glob('docs/course/soa/api/openapi-*.json'))]"`.

## 3.3. Lý do phân rã dịch vụ

Đáp ứng M2.

Việc chia hệ thống thành năm dịch vụ xuất phát từ ranh giới dữ liệu và đặc tính tải thực tế, không chia nhỏ máy móc theo từng bảng hay từng mô-đun (`docs/system/architecture/target.md:7-18`).

- Tách `account` khỏi `energy` vì danh tính, đồng ý người dùng, thành viên hộ gia đình và vòng đời tài khoản Keycloak là một miền độc lập, cần phục vụ chung cho mọi dịch vụ thông qua `ext_authz` của Envoy. Khi tách, mô-đun `home` cũ được cắt đôi: bảng thành viên và lời mời chuyển về `account`, còn hồ sơ nhà và số đo ở lại `energy` (`docs/system/architecture/target.md:73`).
- Giữ `energy` thành một dịch vụ duy nhất gồm bốn tiến trình (`api`, `insight`, `nilm`, `replay`) thay vì tách tiếp `nilm`, `billing` hay `insight`. Tiến trình `nilm` ghi kết quả ước tính thiết bị, mốc kiểm tra và trạng thái chạy trong cùng một giao dịch TimescaleDB; cả bốn mô-đun `energy`, `billing`, `expect`, `insight` đều đọc trực tiếp cùng khối số đo và ước tính với lưu lượng thiết kế khoảng 105 nghìn số đo mỗi nhà mỗi ngày (`docs/system/architecture/target.md:11`). Tách nhỏ khối này sẽ buộc phải nhân bản dữ liệu chuỗi thời gian hai chiều mà không mang lại lợi ích độc lập triển khai.
- Tách `notification` khỏi `insight` để giải quyết bốn vấn đề cụ thể trong kiến trúc đơn khối cũ (`docs/system/architecture/target.md:12`). Trước khi tách, lời gọi SMTP kéo dài tới 20 giây mỗi người chạy ngay trong giao dịch giữ khóa dòng cơ sở dữ liệu; việc gửi Telegram không có thử lại và không kiểm tra đồng ý; mã gửi thư đọc thẳng bảng của cả `account` và `energy`; hệ thống chưa có trạng thái giao hàng rõ ràng (`PENDING`, `SENDING`, `SENT`, `DEAD`). Sau khi tách, chỉ `notification` giao tiếp với SMTP và Telegram, nhận sự kiện qua RabbitMQ và gửi ngoài giao dịch.
- Tách `copilot` khỏi `energy` vì trợ lý Wappi có vòng đời thay đổi nhanh (prompt, công cụ, nhà cung cấp LLM, lưu trữ vector `pgvector`) và độ trễ phụ thuộc vào mô hình bên ngoài (timeout 20 giây cho OpenRouter, 120 giây cho `text2sql`). Khi `copilot` chậm hoặc quá tải, các luồng cốt lõi như bảng điều khiển trực tiếp, hóa đơn và cảnh báo của `energy` không bị ảnh hưởng.
- Tách `text2sql` với bản đọc riêng (`schema analytics`) vì dịch vụ này cho phép LLM sinh câu lệnh SQL tự do. Việc trỏ trực tiếp câu SQL sinh ra vào cơ sở dữ liệu vận hành `energy-db` vừa vi phạm nguyên tắc dữ liệu riêng, vừa gây rủi ro tải lên TimescaleDB. Thay vào đó, `text2sql-worker` kéo dữ liệu tổng hợp giờ và ngày từ `energy` qua `GET /internal/export/{dataset}?since=` và thực thi SQL của người dùng trên role chỉ đọc `analytics_ro` kèm token phạm vi mờ (`docs/system/architecture/target.md:183-189`).

## 3.4. Cơ sở dữ liệu riêng và ranh giới sở hữu dữ liệu

Đáp ứng M2.

Mỗi dịch vụ sở hữu một thực thể cơ sở dữ liệu độc lập trong `docker-compose.yml` và không có dịch vụ nào được đọc hay ghi trực tiếp vào cơ sở dữ liệu của dịch vụ khác. Tổng cộng hệ thống chạy sáu container PostgreSQL (năm cơ sở dữ liệu dịch vụ và một `keycloak-db`) cùng một cơ sở dữ liệu vector `qdrant`.

*Bảng 3.2. Danh sách cơ sở dữ liệu, công nghệ lưu trữ, vai trò truy cập và cây migration.*

| Container CSDL | Dịch vụ sở hữu | Image trong compose | Role chạy runtime | Cây migration Alembic |
|---|---|---|---|---|
| `db` | `energy` | `timescale/timescaledb:2.31.0-pg18` (`docker-compose.yml:34`) | `wattprint_app` / `wattprint_ingest` / `wattprint_copilot_ro` | `services/core/alembic/` |
| `account-db` | `account` | `postgres:18-alpine` (`docker-compose.yml:164`) | `account_app` | `services/account/alembic/` |
| `copilot-db` | `copilot` | `pgvector/pgvector:pg18` (`docker-compose.yml:184`) | `copilot_app` | `services/copilot/alembic/` |
| `notification-db` | `notification` | `postgres:18-alpine` (`docker-compose.yml:146`) | `notification_app` | `services/notification/alembic/` |
| `text2sql-db` | `text2sql` | `postgres:18-alpine` (`docker-compose.yml:204`) | `text2sql_app` (ghi), `analytics_ro` (chạy SQL AI) | `services/text2sql/alembic/` |
| `keycloak-db` | `keycloak` | `postgres:18-alpine` (`docker-compose.yml:62`) | `keycloak` | Do Keycloak tự quản lý |
| `qdrant` | `text2sql` | `qdrant/qdrant:v1.20.1` (`docker-compose.yml:222`) | API nội bộ trên mạng Docker | Không dùng Alembic |

Ba cơ chế kỹ thuật bảo vệ ranh giới dữ liệu trong toàn bộ vòng đời phát triển:

- Kiểm tra tĩnh tự động bằng script `services/core/scripts/check_ownership.py` và `check_boundaries.py`. Script quét toàn bộ khóa ngoại ORM, câu lệnh SQL thô và đường dẫn import chéo giữa năm dịch vụ. Kết quả chạy kiểm tra trên mã nguồn hiện tại đạt 0 khóa ngoại chéo, 0 câu SQL chéo và 0 import chéo (`{"fk": 0, "sql": 0, "import": 0}`, `ownership ok`). Mười hai khóa ngoại chéo cơ sở dữ liệu cũ đã chuyển thành cột định danh thường kèm cơ chế dọn dữ liệu tương ứng qua saga xóa tài khoản và sự kiện `account.member.removed`, `account.guest.expired` (`docs/system/architecture/target.md:52-63`).
- Tách quyền tài khoản cơ sở dữ liệu theo nguyên tắc tối thiểu. Mỗi dịch vụ riêng (`account`, `copilot`, `notification`, `text2sql`) dùng role chủ sở hữu (`*_MIGRATE_DATABASE_URL`) để chạy `alembic upgrade head` lúc khởi động, sau đó cấp quyền đọc ghi dòng cho role `*_app` thông qua `libs/wattprint_common/wattprint_common/db_roles.py` (`docs/system/deploy.md:133`). Nhờ vậy, tiến trình phục vụ HTTP không có quyền sửa hay xóa cấu trúc bảng. Các bảng legacy của `notification`, `account` và `copilot` từng tồn tại trong `energy-db` đã được sao lưu và xóa hẳn qua hai revision migration `a8d3f6b1c4e7` và `c5e9a2d7f1b8` (`docs/work/2026-12-09-course-docs/evidence.md:163-174`).
- Ghi nhận trung thực hai điểm dùng chung còn lại ở mức mã nguồn: cả năm dịch vụ dùng chung gói thư viện nội bộ `libs/wattprint_common` (chứa `ServiceClient`, khung sự kiện RabbitMQ, lớp ngoại lệ chuẩn và tiện ích phân quyền CSDL) và dùng chung một tệp khóa thư viện `uv.lock` ở thư mục gốc (`pyproject.toml:1-54`). Mỗi `Dockerfile` chỉ sao chép `libs/` và mã nguồn của đúng dịch vụ mình, không sao chép mã của dịch vụ khác; tuy nhiên do dùng chung `uv.lock`, một số thư viện nặng như `lightgbm` và `pandas` vẫn nằm trong image của các dịch vụ không dùng tới chúng (quyết định D5, `docs/system/architecture/target.md:211`).

Chạy lại kiểm tra ranh giới dữ liệu và mô-đun: `uv run python services/core/scripts/check_boundaries.py` và `uv run python services/core/scripts/check_ownership.py`.

## 3.5. Vai trò của API Gateway Envoy

Đáp ứng M2, M4.

Envoy (`envoyproxy/envoy:v1.34.1`, `docker-compose.yml:508`) là cổng duy nhất công bố ra ngoài của phần API trên cổng `21093`. Bốn dịch vụ `account`, `api`, `copilot` và `notification` chỉ dùng `expose` trong mạng Docker nội bộ, không mở cổng ra máy chủ (`docker-compose.yml:258-447`). Cấu hình định tuyến và chuỗi bộ lọc nằm tập trung trong `envoy/envoy.yaml` (257 dòng) và không chứa bất kỳ luật nghiệp vụ nào.

Chuỗi xử lý một yêu cầu đi qua Envoy gồm năm bước tuần tự:

1. Chuẩn hóa đường dẫn và gán mã truy vết: Envoy bật `normalize_path: true`, `merge_slashes: true` và `generate_request_id: true` (`envoy/envoy.yaml:16-40`) để chặn thủ thuật vượt khớp đường dẫn như `//docs` hay `%2F`, đồng thời gắn `X-Request-Id` xuyên suốt nhật ký của mọi dịch vụ.
2. Trần tải toàn cục (`local_ratelimit`): đặt mức trần 2.000 yêu cầu mỗi giây cho toàn cổng (`envoy/envoy.yaml:50-56`). Hệ thống cố ý không đặt giới hạn theo địa chỉ IP tại Envoy vì ứng dụng web Next.js hoạt động theo mô hình BFF, khiến mọi yêu cầu từ trình duyệt đều mang chung IP máy chủ Next.js (`docs/system/architecture/target.md:128`). Giới hạn theo từng người dùng (20 câu chat mỗi phút, 10 lần thử mã mời, 5 khách demo mỗi khách truy cập) nằm tại dịch vụ tương ứng nơi có danh tính và ngữ cảnh dữ liệu.
3. Xác thực JWT (`jwt_authn`): kiểm tra chữ ký RS256, `iss` và `aud` từ header `Authorization: Bearer` dựa trên JWKS tải từ Keycloak với bộ nhớ đệm 3.600 giây (`envoy/envoy.yaml:57-77`). Payload đã kiểm chứng được chuyển tiếp qua header `x-jwt-payload`. Các route công khai như `/api/v1/health`, `/api/v1/homes/provinces`, `/api/v1/demo/homes` và các route tạo/làm mới khách demo tắt `jwt_authn` và xóa mọi header định danh giả mạo do client tự gửi (`envoy/envoy.yaml:123-149`).
4. Phân quyền hộ gia đình (`ext_authz`): với mọi route cần đăng nhập, Envoy gọi `GET /api/v1/internal/authz` tới `account` với timeout 2 giây, đính kèm `x-service-key` (`envoy/envoy.yaml:78-105`). Dịch vụ `account` kiểm tra thêm `azp` và `typ=Bearer`, tạo hồ sơ lần đầu nếu cần, rồi trả về tám header ngữ cảnh (`x-account-id`, `x-home-id`, `x-home-role`, `x-home-detail`, `x-home-demo`, `x-home-owner`, `x-consents`, `x-user-roles`). Envoy ghi đè mọi header cùng tên và gắn thêm `x-gateway-key` (`envoy/envoy.yaml:116`) để dịch vụ phía sau xác nhận yêu cầu thực sự đi từ gateway.
5. Định tuyến, timeout, thử lại và bulkhead: Envoy chặn trực tiếp `/docs`, `/redoc`, `/openapi.json` và `/api/v1/internal/*` bằng mã 404 (`envoy/envoy.yaml:151-161`). Các route còn lại được chuyển tới `notification`, `account`, `copilot` hoặc `api` với timeout riêng từ 2 giây (`/health`) đến 120 giây (`DELETE /homes/current/history`); hai luồng SSE tắt timeout tổng và dùng `idle_timeout` 300 giây cho `/energy/stream` và 150 giây cho `/copilot/chat` (`envoy/envoy.yaml:192-195`). Chính sách thử lại chỉ áp dụng tối đa 1 lần cho một số route `GET` khi gặp `connect-failure,refused-stream,reset` (`envoy/envoy.yaml:169,177,188,212`). Mỗi cluster gắn bulkhead giới hạn 256 kết nối, 128 yêu cầu chờ và 256 yêu cầu đồng thời (`envoy/envoy.yaml:223-251`).

Đánh đổi thiết kế quan trọng tại Envoy là cơ chế đóng khi lỗi (`failure_mode_allow: false`, `status_on_error: ServiceUnavailable` tại `envoy/envoy.yaml:82-84`). Nếu dịch vụ `account` ngừng hoạt động, mọi route cần đăng nhập trả về 503 thay vì cho phép đi qua mà thiếu kiểm tra quyền hộ gia đình; trong khi đó các route công khai và `/api/v1/health` vẫn hoạt động bình thường. Ngoài ra, Envoy không bật `outlier_detection` vì mỗi cluster hiện chỉ có một host, nên cơ chế loại host sẽ kích hoạt chế độ panic hoặc ngắt toàn bộ API 30 giây ngay cả khi gặp lỗi nghiệp vụ 503 như `demo_full`; vai trò ngắt mạch được đặt ở `ServiceClient` cho từng dịch vụ đích (`envoy/envoy.yaml:225-227`).

Chạy lại kiểm tra cấu hình Envoy: `docker compose exec -T envoy envoy --mode validate -c /etc/envoy/envoy.yaml`.

## 3.6. Ngăn xếp công nghệ và kiến trúc triển khai

Đáp ứng M7.

### Ngăn xếp công nghệ

Toàn bộ năm dịch vụ backend viết bằng Python 3.14 trên nền FastAPI bất đồng bộ nhằm dùng chung một hệ sinh thái công cụ kiểm thử, định dạng và thư viện giao tiếp nội bộ (`pyproject.toml:4-46`). Bảng 3.3 tổng hợp các thành phần công nghệ chính đã đối chiếu trực tiếp từ `pyproject.toml` và `docker-compose.yml`.

*Bảng 3.3. Ngăn xếp công nghệ của hệ thống WattPrint.*

| Lớp | Công nghệ và phiên bản | Vai trò trong hệ thống | Nguồn đối chiếu |
|---|---|---|---|
| Ngôn ngữ và khung web backend | Python `>=3.14`, FastAPI `>=0.115`, Uvicorn `>=0.30`, Pydantic Settings `>=2.4` | API REST, SSE, kiểm tra kiểu dữ liệu đầu vào và xuất đặc tả OpenAPI cho cả năm dịch vụ | `pyproject.toml:4-8` |
| Truy cập dữ liệu và migration | SQLAlchemy 2 asyncio, `asyncpg`, Alembic `>=1.13`, `pgvector` | ORM bất đồng bộ, quản lý phiên bản lược đồ độc lập từng dịch vụ và truy vấn vector | `pyproject.toml:9-13` |
| Giao tiếp liên dịch vụ và broker | `httpx>=0.27`, `aio-pika>=10.2.3`, RabbitMQ `4-management` | `ServiceClient` HTTP có breaker/bulkhead; trao đổi sự kiện bất đồng bộ có outbox, inbox và DLQ | `pyproject.toml:16,18`, `docker-compose.yml:238` |
| Trí tuệ nhân tạo và tách tải | PyTorch `>=2.15` (nhóm `nilm`), LightGBM `>=4.6`, LangGraph `>=1.2.23`, `sqlglot`, Presidio (nhóm `text2sql`) | Tách tải thiết bị NILM, dự báo tiêu thụ điện, luồng sinh SQL an toàn và ẩn danh dữ liệu cá nhân | `pyproject.toml:17,24-46` |
| Gateway và xác thực | Envoy `v1.34.1`, Keycloak `26.2`, `pyjwt[crypto]>=2.15` | Cổng vào duy nhất, kiểm JWT/JWKS, gọi `ext_authz`, đăng nhập OIDC và giao diện đăng nhập riêng (`wattprint-keycloak-theme.jar`) | `docker-compose.yml:79,508`, `docs/system/deploy.md:76` |
| Lưu trữ và hạ tầng phụ trợ | TimescaleDB `2.31.0-pg18`, PostgreSQL `18-alpine`, `pgvector:pg18`, Qdrant `v1.20.1`, Mailpit `v1.27.4` | Chuỗi thời gian số đo, năm CSDL nghiệp vụ, chỉ mục ngữ nghĩa `text2sql` và hộp thư thử nghiệm SMTP | `docker-compose.yml:34-230` |
| Ứng dụng khách (ngoài compose backend) | Next.js (App Router, BFF, `wattprint-nextjs`), Expo React Native (`wattprint-expo`) | Giao diện web đầy đủ cho các vai trò; ứng dụng Android đã nối API thật 7 miền và còn 5 phần mock (chưa thử trên máy thật) | `docs/system/deploy.md:6`, `wattprint-expo/docs/course/README.md` |

Nhóm thư viện `nilm` (yêu cầu `numpy>=2.5.4`) và `text2sql` (Presidio yêu cầu `numpy<2.5`) xung đột phiên bản nên được khai báo rõ trong `conflicts` của `pyproject.toml:50`. Không có image Docker hay môi trường ảo nào cài đồng thời cả hai nhóm này.

### Kiến trúc triển khai Docker Compose và bản server

Toàn bộ hệ thống backend đóng gói bằng năm `Dockerfile` riêng (`services/{account,copilot,core,notification,text2sql}/Dockerfile`) và điều phối trong một tệp `docker-compose.yml` gồm đúng 22 dịch vụ container. Hai mươi hai dịch vụ này chia làm bốn nhóm:

- Bảy kho lưu trữ: `db`, `account-db`, `copilot-db`, `notification-db`, `text2sql-db`, `keycloak-db`, `qdrant`.
- Bốn hạ tầng dùng chung: `rabbitmq`, `keycloak`, `envoy`, `mailpit`.
- Chín tiến trình dịch vụ chạy thường trực: `account`, `api`, `insight`, `nilm`, `replay`, `copilot`, `notification`, `text2sql`, `text2sql-worker`.
- Hai container khởi tạo chạy một lần: `seed` (giải nén dữ liệu mẫu REFIT House 2, nạp nhà demo và tài khoản mẫu) và `analytics-setup` (cấu hình kết nối bản đọc cho `text2sql`). Các tiến trình `replay` và `nilm` chờ `seed` hoàn tất trước khi chạy (`docs/work/2026-12-09-course-docs/status.md:54`).

Chạy lại đếm số dịch vụ trong `docker-compose.yml`: `docker compose config --services | Measure-Object -Line` (kết quả thực tế: 22 dịch vụ).

Hệ thống hỗ trợ hai chế độ triển khai rõ rệt:

1. Chế độ demo một lệnh (`docker compose up -d --build`): mọi biến môi trường trong `docker-compose.yml` đều có giá trị demo mặc định khớp với `.env.example` (kể cả `CONSENT_ENFORCED=true`), kiểm tra tự động bằng `tests/contract/test_demo_env.py`. Khi khởi động, mỗi dịch vụ API tự chạy `alembic upgrade head` trước khi mở cổng Uvicorn, còn các worker (`insight`, `nilm`, `replay`, `text2sql-worker`) ghi đè `command` nên không chạy migration trùng lặp (`docs/system/architecture/target.md:211`). Kịch bản `scripts/smoke_up.sh` kiểm tra 10 điểm health và luồng khách demo trên stack dev `btl-wattprint` đạt `smoke: PASS in 8 s` (`docs/work/2026-12-09-course-docs/evidence.md:186`).
2. Chế độ server (`docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`): tệp phủ `docker-compose.prod.yml` thay mọi mật khẩu và khóa bằng cú pháp bắt buộc `${VAR:?}` để compose dừng ngay nếu thiếu bí mật (`docker-compose.prod.yml:7-31`). Cơ sở dữ liệu chính `db` chuyển sang dịch vụ ngoài (đẩy container `db` vào profile `local-db`), `mailpit` ẩn sau profile `dev-mail`, mọi cổng loopback của cơ sở dữ liệu, RabbitMQ và `text2sql` bị gỡ bằng `!reset []`, chỉ còn Envoy và Keycloak mở cổng sau reverse proxy TLS cho miền `*.ript.vn` với `XFF_TRUSTED_HOPS=1` (`docker-compose.prod.yml:35-93`). Kiểm tra độ phủ bí mật được khóa bằng 4 bài test trong `tests/contract/test_prod_compose.py`.

Ghi nhận trung thực về giới hạn kiểm chứng triển khai: thử nghiệm dựng đồng thời một bản clone sạch thứ hai trên máy phát triển (VM Docker giới hạn 8 GB RAM trong khi stack dev đang chạy) đã dừng ở container `rabbitmq` bị lỗi bộ nhớ (`erl_crash.dump`) nên thời gian dựng hoàn chỉnh trên máy trống chưa được đo (`docs/work/2026-12-09-course-docs/evidence.md:184-186`). Tệp phủ `docker-compose.prod.yml` đã qua kiểm tra `docker compose config -q` và 4 bài test hợp đồng, và chạy trên máy chủ thật từ ngày 09/12/2026 (mọi service healthy), với cơ sở dữ liệu energy vẫn là container `db` của compose (`docs/system/deploy.md:3,66`).

## 3.7. Bảng quyết định thiết kế

Đáp ứng M2, M7.

Mọi lựa chọn kiến trúc của WattPrint đều gắn với một bài toán vận hành cụ thể thay vì chạy theo công nghệ. Bảng 3.4 tóm tắt mười quyết định thiết kế chủ chốt, phương án bị loại và lý do kèm bằng chứng trong kho mã.

*Bảng 3.4. Tổng hợp mười quyết định thiết kế kiến trúc của WattPrint.*

| STT | Quyết định đã chọn | Phương án đã loại | Lý do và bằng chứng |
|---|---|---|---|
| 1 | Giữ Python/FastAPI và Keycloak 26.2 | Viết lại bằng Node.js/Express | Mã nguồn đã có nền tảng kiểm thử lớn, tích hợp sẵn PyTorch cho NILM và LightGBM cho dự báo, đồng thời web và Expo đã nối xong OIDC với Keycloak (`docs/system/architecture/target.md:9`) |
| 2 | Chia thành năm dịch vụ (`account`, `energy`, `copilot`, `notification`, `text2sql`) | Chia ba dịch vụ tối thiểu hoặc tách nhỏ `energy` | Khớp đúng ranh giới dữ liệu thật sau khi gỡ 12 khóa ngoại và 14 câu SQL chéo; kiểm chứng 0 vi phạm bởi `check_ownership.py` (`docs/system/architecture/target.md:10`) |
| 3 | Giữ `energy` là một dịch vụ bốn tiến trình (`api`, `insight`, `nilm`, `replay`) | Tách riêng `nilm`, `billing`, `insight` thành dịch vụ độc lập | `nilm` ghi ước tính và checkpoint trong một giao dịch; bốn mô-đun cùng đọc ~105 nghìn số đo mỗi nhà mỗi ngày, tách ra sẽ gây sao chép dữ liệu lớn hai chiều (`docs/system/architecture/target.md:11`) |
| 4 | Tách dịch vụ `notification` dùng hàng gửi hai pha và RabbitMQ | Giữ job gửi thư 60 giây trong `insight` | Loại bỏ lời gọi SMTP 20 giây nằm trong giao dịch khóa dòng, bổ sung thử lại và kiểm đồng ý lúc gửi cho cả email và Telegram (`docs/system/architecture/target.md:12,141-145`) |
| 5 | Mỗi dịch vụ một container cơ sở dữ liệu riêng và hai role (`owner` và `*_app`) | Một cụm PostgreSQL dùng chung nhiều schema | Cô lập hoàn toàn lỗi cơ sở dữ liệu khi thử nghiệm tắt một DB; role runtime chỉ có quyền đọc ghi dòng (`libs/wattprint_common/wattprint_common/db_roles.py`) |
| 6 | Dùng Envoy làm API Gateway kiểm JWT và gọi `ext_authz` (fail-closed) | Kong, Nginx hoặc để từng dịch vụ tự kiểm JWT và đọc bảng thành viên | Gom kiểm tra JWT và quyền hộ gia đình về một cổng duy nhất, tránh nhân bản logic ở bốn dịch vụ; chấp nhận đánh đổi fail-closed 503 khi `account` ngừng hoạt động (`envoy/envoy.yaml:57-105`) |
| 7 | Dùng RabbitMQ (quorum queue, outbox, inbox, DLQ) cho cảnh báo và dọn dữ liệu | Poll cơ sở dữ liệu định kỳ hoặc triển khai Kafka | Bảo đảm không mất sự kiện khi bên nhận tạm tắt, phù hợp quy mô vài nghìn sự kiện mỗi ngày; cố ý không đưa số đo thô hay SSE qua broker (`docs/system/architecture/target.md:15,112`) |
| 8 | Dùng saga HTTP đồng bộ cho xóa tài khoản (`DELETE /users/me`) | Saga hoàn toàn bất đồng bộ qua hàng đợi | Người dùng chờ phản hồi ngay (204 nếu xong trong 8 giây, 202 kèm `saga_id` nếu chưa xong); lời gọi `erase` có `Idempotency-Key` để vòng quét chạy lại an toàn (`services/account/account_service/services/account.py:49-233`) |
| 9 | Cấp bản đọc riêng (`schema analytics`) cho `text2sql` kéo theo watermark | Cho `text2sql` truy vấn thẳng view `copilot_ro` trên `energy-db` | Ngăn SQL do LLM sinh ra làm nghẽn TimescaleDB và giữ nguyên tắc không chạm DB chéo; `energy` sập thì `text2sql` vẫn trả lời từ bản đọc đã đồng bộ (`docs/system/architecture/target.md:17,183-189`) |
| 10 | Đóng gói sẵn `wattprint-keycloak-theme.jar` trong repo và tách `docker-compose.prod.yml` | Build multi-stage theme từ repo web hoặc dùng chung một tệp compose cho mọi môi trường | Mã nguồn theme nằm ở repo `wattprint-nextjs`, commit sẵn tệp `.jar` giúp clone một repo `wattprint-fastapi` chạy ngay bằng một lệnh; tệp prod ép `${VAR:?}` ngăn rò mật khẩu demo (quyết định D1, D16) |
