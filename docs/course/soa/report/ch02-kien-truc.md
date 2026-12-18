# Chương 2. Kiến trúc hướng dịch vụ

Chương này mô tả cách nhóm chia phần máy chủ thành năm service, dữ liệu mỗi service sở hữu, cổng Envoy và công nghệ dùng ở từng lớp.

## 2.1. Sơ đồ tổng thể

Backend của WattPrint gồm năm service nghiệp vụ là `account`, `energy`, `copilot`, `notification` và `text2sql`. Mỗi service có mã nguồn riêng trong `services/`, `Dockerfile` riêng và cơ sở dữ liệu riêng. Envoy là điểm vào duy nhất từ ứng dụng khách, theo mẫu API Gateway [1]. Keycloak cấp token đăng nhập. RabbitMQ chuyển sự kiện giữa các service.

![Hình 2.1. Kiến trúc tổng thể của WattPrint](img/ch03-kien-truc-tong-the.png)

Hình 2.1 chia hệ thống thành ba lớp giao tiếp:

- Ứng dụng khách gọi Envoy. Envoy kiểm tra token với khóa công khai của Keycloak, hỏi `account` về quyền trong nhà rồi chuyển yêu cầu tới service đích.
- Service gọi service bằng HTTP nội bộ khi cần câu trả lời ngay. Các lời gọi này đi qua lớp `ServiceClient` dùng chung, có timeout, thử lại, circuit breaker và bulkhead (chương 4). Riêng luồng SSE từ `copilot` tới `text2sql` dùng `httpx` trực tiếp (mục 7.4).
- Service báo cho service khác một việc đã xảy ra bằng sự kiện RabbitMQ. Bên phát ghi sự kiện vào bảng outbox trong cùng giao dịch, bên nhận ghi vào bảng inbox để không xử lý một sự kiện hai lần.

`text2sql` không có route nào trong Envoy. Chỉ `copilot` và `energy` gọi nó trong mạng nội bộ, bằng khóa dịch vụ riêng. Trên máy lập trình, API quản trị của `text2sql` mở thêm ở `127.0.0.1:21101`, chỉ máy đó gọi được. Bản chạy thật bỏ cổng này.

## 2.2. Service, dữ liệu và trách nhiệm

Bảng 2.1 tóm tắt trách nhiệm, dữ liệu, tiến trình và số thao tác API của từng service.

| Service | Trách nhiệm | Dữ liệu sở hữu | Tiến trình | Thao tác API |
|---|---|---|---|---|
| `account` | Hồ sơ người dùng, đồng ý dùng dữ liệu, thành viên và mã mời, tài khoản khách, xác minh thao tác nhạy cảm, saga xóa tài khoản, trả lời `ext_authz` cho Envoy | `account-db` (PostgreSQL 18): `tb_users`, `tb_consent`, `tb_home_member`, `tb_home_invite`, `tb_deletion_saga`, `tb_guest_provision`, `tb_account_codes`, `tb_account_audit` | 1 tiến trình FastAPI, kèm vòng phát outbox và vòng quét saga, khách hết hạn | 31 |
| `energy` (mã ở `services/core`) | Hồ sơ nhà, nhận số đo, tách tải NILM, bảng điều khiển REST và SSE, tiền điện, dự báo, cảnh báo, ngưỡng theo dõi, kế hoạch tiết kiệm, công cụ cho Wappi | `db` (TimescaleDB): `tb_home`, `tb_meter`, `tb_device`, `tb_reading`, `tb_device_estimate`, `tb_bill`, `tb_alert`, `tb_watch`, `tb_savings_plan` và các bảng tổng hợp | 4 tiến trình: `api`, `insight`, `nilm`, `replay` | 31 |
| `copilot` | Hội thoại Wappi qua SSE, gọi mô hình ngôn ngữ, gọi công cụ, thẻ hành động cần xác nhận, giọng nói, tra cứu văn bản pháp luật | `copilot-db` (PostgreSQL 18 có pgvector): `ai_conversation`, `ai_message`, `ai_action`, `ai_tool_call`, `ai_speech`, `tb_document`, `tb_chunk` | 1 tiến trình FastAPI, kèm consumer sự kiện | 15 |
| `notification` | Tùy chọn nhận tin, nhận sự kiện, hàng gửi email, FCM và Telegram, trạng thái đã đọc, tổng kết tuần | `notification-db` (PostgreSQL 18): `tb_preference`, `tb_notification`, `tb_device_token` | 1 tiến trình FastAPI, kèm consumer và vòng gửi | 8 |
| `text2sql` | Sinh và chạy SQL an toàn từ câu hỏi, giới hạn theo nhà và mức chi tiết, giữ bản đọc dữ liệu tổng hợp | `text2sql-db` (PostgreSQL 18, schema `analytics` là bản đọc) và Qdrant | 2 tiến trình: `text2sql`, `text2sql-worker` | 63, chỉ nội bộ |

Bảng 2.1. Service, trách nhiệm và dữ liệu sở hữu.

Ngoài các bảng nghiệp vụ, mỗi service phát sự kiện có bảng `tb_outbox`. Mỗi service nhận sự kiện có bảng `tb_processed_message`. Các route ghi nhận `Idempotency-Key` lưu khóa vào `tb_idempotency` của chính service đó.

Envoy chuyển 85 thao tác tới bốn service đầu. Số này đếm từ tệp OpenAPI của từng service, không tính `/health` (chương 3).

## 2.3. Lý do chia service

Nhóm chia theo ranh giới dữ liệu và theo cách mỗi phần chịu tải, không chia theo từng bảng hay từng màn hình.

- `account` tách riêng vì danh tính, đồng ý và thành viên trong nhà là dữ liệu mà mọi service đều cần hỏi. Envoy hỏi `account` một lần cho mỗi yêu cầu qua `ext_authz`, nên các service khác không tự đọc bảng thành viên.
- `energy` giữ bốn tiến trình trong một service. Tiến trình `nilm` ghi ước tính thiết bị và mốc xử lý trong cùng một giao dịch. Tiền điện, dự báo và cảnh báo cùng đọc chuỗi số đo và ước tính theo thiết bị. Trên stack demo, ba nhà ghi 31 465 số đo công tơ tổng trong 24 giờ, khoảng 10 nghìn số đo mỗi nhà mỗi ngày. Tách các phần này thành service riêng sẽ phải chép chuỗi dữ liệu đó qua lại mà không được lợi gì khi triển khai.
- `copilot` tách khỏi `energy` vì độ trễ của nó phụ thuộc mô hình ngôn ngữ bên ngoài, có lượt chat kéo dài hàng chục giây. Khi `copilot` chậm hoặc dừng, bảng điều khiển và cảnh báo vẫn chạy.
- `notification` tách khỏi `insight` để việc gửi thư không nằm trong giao dịch tính cảnh báo. Ở bản một API trước đây, một lần gửi SMTP có thể giữ khóa dòng tới 20 giây. Nay `notification` nhận sự kiện, ghi vào hàng gửi rồi gửi ngoài giao dịch, có thử lại theo từng kênh.
- `text2sql` tách riêng vì nó chạy câu SQL do mô hình ngôn ngữ sinh ra. Câu SQL đó chạy trên bản đọc riêng của `text2sql`, dưới role chỉ đọc `analytics_ro`, nên không làm nặng TimescaleDB của `energy`. Tiến trình `text2sql-worker` kéo dữ liệu tổng hợp theo giờ và ngày từ `energy` qua HTTP.

## 2.4. Cơ sở dữ liệu riêng

Mỗi service có một container cơ sở dữ liệu, theo mẫu database per service [2]. Không service nào đọc hay ghi cơ sở dữ liệu của service khác.

| Container | Service sở hữu | Image | Migration |
|---|---|---|---|
| `db` | `energy` | `timescale/timescaledb:2.31.0-pg18` | `services/core/alembic` |
| `account-db` | `account` | `postgres:18-alpine` | `services/account/alembic` |
| `copilot-db` | `copilot` | `pgvector/pgvector:pg18` | `services/copilot/alembic` |
| `notification-db` | `notification` | `postgres:18-alpine` | `services/notification/alembic` |
| `text2sql-db` | `text2sql` | `postgres:18-alpine` | `services/text2sql/alembic` |
| `qdrant` | `text2sql` | `qdrant/qdrant:v1.20.1` | Không dùng |
| `keycloak-db` | Keycloak | `postgres:18-alpine` | Keycloak tự quản lý |

Bảng 2.2. Cơ sở dữ liệu của từng service.

Ba cơ chế giữ ranh giới này:

- Script `check_ownership.py` quét khóa ngoại, câu SQL và lệnh import giữa các service. Kết quả trên mã hiện tại là 0 khóa ngoại chéo, 0 câu SQL chéo và 0 import chéo. CI chạy script này ở mỗi lần đẩy mã lên nhánh `main` và ở mỗi pull request.
- Mỗi service chạy migration bằng role chủ sở hữu khi khởi động, rồi phục vụ yêu cầu bằng role `*_app` chỉ có quyền đọc ghi dòng. Tiến trình phục vụ HTTP vì vậy không sửa được cấu trúc bảng.
- Khi một người dùng bị xóa hoặc rời nhà, dữ liệu liên quan ở service khác được dọn bằng saga hoặc sự kiện, không bằng khóa ngoại.

Các service dùng chung gói `libs/wattprint_common`. Gói này chứa `ServiceClient`, khung sự kiện, lớp lỗi chuẩn và tiện ích phân quyền cơ sở dữ liệu. Nó không chứa quy tắc nghiệp vụ hay mô hình dữ liệu của service nào.

## 2.5. API Gateway

Envoy 1.34.1 là điểm vào duy nhất của ứng dụng khách, ở cổng 21093. Bốn service phía sau chỉ mở cổng 11093 trong mạng Docker. Tệp `envoy/envoy.yaml` có bốn cluster nghiệp vụ là `api` (service `energy`), `account`, `copilot`, `notification` và một cluster tới Keycloak. Không có cluster tới `text2sql`.

Hình 2.2 cho thấy một yêu cầu có token đi qua các bộ lọc của Envoy và `account` trước khi tới service đích.

![Hình 2.2. Đường đi của một yêu cầu có token qua Envoy](img/h4-1-request-path.png)

Mỗi yêu cầu đi qua bốn bộ lọc theo thứ tự:

1. `local_ratelimit` đặt trần 2 000 yêu cầu mỗi giây cho cả cổng. Nhóm không giới hạn theo địa chỉ IP ở đây vì ứng dụng web là BFF, mọi yêu cầu từ trình duyệt mang cùng IP của máy chủ web. Giới hạn theo người dùng nằm trong service có danh tính.
2. `jwt_authn` [3] kiểm chữ ký, `iss` và `aud` của token trong header `Authorization: Bearer`. Khóa công khai lấy từ Keycloak và được nhớ 3 600 giây.
3. `ext_authz` [4] gọi `account` với timeout 2 giây. `account` kiểm loại token, tạo hồ sơ người dùng lần đầu nếu cần và trả về các header danh tính như `x-account-id`, `x-home-id`, `x-home-role`, `x-home-detail`, `x-consents`.
4. `router` chọn cluster, áp timeout và chính sách thử lại theo route.

Envoy ghi đè header `x-gateway-key` lên mọi yêu cầu chuyển đi. Service đích chỉ tin các header danh tính khi khóa này đúng, nên một lời gọi thẳng vào service không giả được danh tính. Ở route công khai, Envoy xóa các header danh tính do client tự gửi.

Gateway không chứa quy tắc nghiệp vụ. Tệp cấu hình chỉ có xác thực, định tuyến, giới hạn tải, timeout và thử lại. Câu hỏi "người này có được sửa nhà không" do service sở hữu dữ liệu trả lời.

`ext_authz` đặt `failure_mode_allow: false`. Khi `account` dừng, mọi route cần đăng nhập trả 503, không có yêu cầu nào đi qua mà thiếu kiểm tra quyền. Route công khai như `/api/v1/health` và `/api/v1/homes/provinces` vẫn trả 200. Nhóm chọn đánh đổi này để người bị khóa hoặc đang bị xóa tài khoản không gọi được API trong lúc `account` không trả lời.

Envoy chuẩn hóa đường dẫn trước khi khớp route, gồm `normalize_path` và `merge_slashes`. Các đường dẫn `/docs`, `/redoc`, `/openapi.json` và mọi đường dẫn dưới `/api/v1/internal` trả 404 tại cổng, kể cả khi viết dạng `//docs`.

## 2.6. Công nghệ

Bảng 2.3 liệt kê công nghệ theo từng lớp của hệ thống.

| Lớp | Công nghệ | Dùng để |
|---|---|---|
| Service | Python 3.14, FastAPI, Uvicorn, Pydantic | API REST, SSE, kiểm tra đầu vào, sinh OpenAPI |
| Dữ liệu | SQLAlchemy 2 async, asyncpg, Alembic, TimescaleDB 2.31, PostgreSQL 18, pgvector, Qdrant 1.20 | Chuỗi thời gian số đo, dữ liệu từng service, migration riêng từng service, tìm kiếm vector |
| Giao tiếp | httpx, aio-pika, RabbitMQ 4 | `ServiceClient` HTTP và sự kiện có outbox, inbox, DLQ |
| Cổng và danh tính | Envoy 1.34.1, Keycloak 26.4.7, PyJWT | Điểm vào duy nhất, kiểm token, đăng nhập OIDC |
| AI | PyTorch (NILM), LightGBM (dự báo), LangGraph, sqlglot, Presidio (text2sql), OpenRouter | Tách tải, dự báo, sinh SQL an toàn, ẩn thông tin cá nhân, mô hình ngôn ngữ và giọng nói |
| Ứng dụng khách | Next.js 16 (web), Expo SDK 58 và React Native (Android) | Giao diện người dùng, đăng nhập PKCE, nhận FCM |
| Triển khai | Docker, Docker Compose, GitHub Actions, uv | Đóng gói, chạy cả hệ thống bằng một lệnh, CI |

Bảng 2.3. Công nghệ theo lớp.

Nhóm dùng một ngôn ngữ cho cả năm service để dùng chung công cụ kiểm thử, định dạng mã và gói `wattprint_common`. Mô hình NILM và dự báo đã viết bằng Python từ trước, nên giữ Python tránh phải viết lại phần AI.
