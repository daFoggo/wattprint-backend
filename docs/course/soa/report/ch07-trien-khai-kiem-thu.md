# Chương 7. Triển khai và kiểm thử

WattPrint chạy bằng Docker Compose ở chế độ demo và production. GitHub Actions kiểm tra mã, các collection Postman mô tả hợp đồng qua Envoy, và `pytest` kiểm tra từng service.

## 7.1. Đóng gói container và `docker compose up` hai chế độ

Năm service nghiệp vụ đều có tệp `Dockerfile` độc lập tại `services/core/Dockerfile`, `services/account/Dockerfile`, `services/copilot/Dockerfile`, `services/notification/Dockerfile` và `services/text2sql/Dockerfile`. Toàn bộ hệ thống được gom trong một cấu hình Docker Compose gồm 22 dịch vụ (`docker compose config --services` trả đúng 22 tên): 5 service HTTP, 4 worker nền (`replay`, `insight`, `nilm`, `text2sql-worker`), 2 container khởi tạo (`seed`, `analytics-setup`), 6 cơ sở dữ liệu (`db`, `account-db`, `copilot-db`, `notification-db`, `text2sql-db`, `keycloak-db`), cổng `envoy`, `keycloak`, `rabbitmq`, `qdrant` và `mailpit`.

### 7.1.1. Chế độ demo một lệnh (`docker-compose.yml`)

Chế độ demo dùng trực tiếp tệp gốc `docker-compose.yml` và chạy bằng một lệnh duy nhất:

```bash
docker compose up -d --wait
bash scripts/smoke_up.sh
```

Mọi biến môi trường trong `docker-compose.yml` đều mang sẵn giá trị mặc định khớp với `.env.example` (kiểm tra tự động bởi `tests/contract/test_demo_env.py`), trong đó `CONSENT_ENFORCED` mặc định là `true` để các quy tắc đồng ý hoạt động ngay khi dựng stack (`README.md:14-18`). Bản dựng giao diện đăng nhập Keycloak (`keycloak/providers/wattprint-keycloak-theme.jar`, 2,7 MB) được đưa sẵn vào kho mã để bản clone sạch hiển thị đúng giao diện mà không cần cài Java 21 và Maven (`docs/system/deploy.md:76-81`).

Hai container khởi tạo tự động chạy rồi thoát: `seed` giải nén dữ liệu mẫu REFIT House 2 từ `dataset/archive.zip` (93 MB trong git) cùng mô hình NILM, nạp một năm số đo và tạo sẵn tài khoản demo; `analytics-setup` đăng ký kết nối cho `text2sql`. Hai worker `replay` và `nilm` chờ `seed` hoàn tất mới chạy. Mỗi service tự chạy `alembic upgrade head` bằng role chủ sở hữu khi khởi động, đồng thời tạo hoặc cập nhật role ít quyền `*_app` (`libs/wattprint_common/wattprint_common/db_roles.py`, `docs/system/deploy.md:133`).

Script `scripts/smoke_up.sh` kiểm tra 5 service, gateway, đăng nhập khách demo và kết quả `200` của `GET /api/v1/energy/overview`.

### 7.1.2. Chế độ máy chủ (`docker-compose.prod.yml`)

Production dùng `docker-compose.prod.yml` phủ lên `docker-compose.yml` và nginx kết thúc TLS. Dashboard tại `https://wattprint-dashboard.vercel.app/` và Android dùng API `https://api-wattprint.ript.vn`. Cả hai đăng nhập qua `https://auth-wattprint.ript.vn`.

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Bảng 7.1 đối chiếu các khác biệt giữa hai chế độ.

*Bảng 7.1. So sánh chế độ demo (`docker-compose.yml`) và chế độ máy chủ (`docker-compose.prod.yml`).*

| Hạng mục | Chế độ demo (`docker-compose.yml`) | Chế độ máy chủ (`docker-compose.prod.yml`) | Nguồn kiểm chứng |
|---|---|---|---|
| Bí mật và mật khẩu | Dùng giá trị công khai `${VAR:-demo}` từ `.env.example` | Bắt buộc đặt qua `${VAR:?}`, thiếu biến sẽ dừng ngay trước khi chạy | `docker-compose.prod.yml:7-32` |
| Database chính (`energy`) | Chạy container `db` (TimescaleDB) trong compose | Đưa `db` vào profile `local-db`; bắt buộc cung cấp `DATABASE_URL` và `COPILOT_DATABASE_URL` ngoài compose | `docker-compose.prod.yml:18-23,35-36` |
| Cổng mở ra máy chủ | Mở cổng loopback cho DB, RabbitMQ (`21100`), Mailpit (`21099`), text2sql (`21101`) | Xóa toàn bộ cổng nội bộ bằng `ports: !reset []`; chỉ giữ Envoy (`API_BIND`) và Keycloak (`KEYCLOAK_BIND`) | `docker-compose.prod.yml:46,50,60,83-92,146` |
| Miền và proxy | `localhost`, `XFF_TRUSTED_HOPS=0` | API và Keycloak dùng miền `ript.vn`. Cấu hình origin cho dashboard production, đặt `XFF_TRUSTED_HOPS=1` và `KEYCLOAK_ADMIN_URL`. | `docker-compose.prod.yml` |
| Gửi thư SMTP | Chạy container `mailpit` trên cổng `1025` | Đưa `mailpit` vào profile `dev-mail`; bắt buộc đặt `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_STARTTLS`, `SMTP_AUTH` | `docker-compose.prod.yml:61-63,76-80,120-125` |
| Thông báo Android | Cấu hình FCM khi kiểm thử trên thiết bị | `notification` gửi FCM HTTP v1 cho Firebase `wattprint-8de4f` bằng Application Default Credentials | `docker-compose.prod.yml:125-127` |
| Mã nguồn trong container | `api` mount mã nguồn và bật `--reload` để phát triển | Image mang sẵn mã, bỏ bind mount mã nguồn và bỏ `--reload`, chỉ mount `./dataset:/data:ro` | `docker-compose.prod.yml:108-111,172-189` |

## 7.2. Quy trình CI tự động

Quy trình tích hợp liên tục định nghĩa tại `.github/workflows/ci.yml` và chạy tự động trên mỗi lần `push` vào nhánh `main` hoặc mở `pull_request` (`.github/workflows/ci.yml:3-6`). Quy trình chia thành ba job độc lập chạy trên `ubuntu-latest` với Python 3.14 và `uv`:

1. Job `lint` (`.github/workflows/ci.yml:9-21`): chạy bốn cổng kiểm tra tĩnh gồm `uv run ruff check services libs tests`, `uv run ruff format --check services libs tests`, `uv run python services/core/scripts/check_boundaries.py` (kiểm tra 8 mô-đun trong `core` chỉ import nhau qua `api.py`) và `uv run python services/core/scripts/check_ownership.py` (kiểm tra 0 khóa ngoại, 0 câu SQL, 0 import chéo giữa các service).
2. Job `test` (`.github/workflows/ci.yml:23-64`): dựng hai service container `timescale/timescaledb:2.31.0-pg18` và `rabbitmq:4`, cấu hình `timescaledb.enable_cagg_reorder_groupby = off` rồi chạy toàn bộ `uv run pytest -q` (bỏ qua 2 tệp kiểm thử nhóm sưởi cần `sklearn` thuộc nhóm phụ thuộc `nilm`).
3. Job `text2sql` (`.github/workflows/ci.yml:67-97`): tách riêng vì nhóm phụ thuộc `text2sql` xung đột với `nilm`; dựng `postgres:18-alpine` và `qdrant/qdrant:v1.20.1`, kiểm tra migration bằng `alembic upgrade head && alembic check` rồi chạy `uv run --group text2sql pytest -q -rs services/text2sql/tests`.

## 7.3. Kiểm thử hợp đồng API với 4 bộ Postman (Newman)

Nhóm xây dựng 4 bộ collection Postman trong `docs/course/soa/api/postman/` tương ứng với 4 service đứng sau cổng Envoy (`account`, `energy`, `copilot`, `notification`), kèm môi trường `local.postman_environment.json` trỏ tới `http://localhost:21093/api/v1`. Mỗi collection tự tạo một tài khoản khách demo ở bước đầu, kiểm tra cả các yêu cầu thành công (`200`, `202`, `204`) và các quy tắc từ chối nghiệp vụ (`401`, `403`, `404`, `409`, `422`), rồi gọi `DELETE /users/me` để dọn sạch tài khoản ở bước cuối.

Bảng 7.2 đếm các mục `request` trong [bốn collection](../api/postman/).

| Bộ | Số yêu cầu | Kịch bản tiêu biểu |
|---|---:|---|
| `account` | 15 | Quyền tài khoản, khách demo và lời mời |
| `energy` | 16 | Tổng quan, thiết bị, hóa đơn và hạn chế ghi của `viewer` |
| `copilot` | 16 | Đồng ý Wappi, hội thoại và kiểm tra tệp âm thanh |
| `notification` | 13 | Tùy chọn, danh sách thông báo và gửi thử email |
| Tổng | 60 | Phụ lục A liệt kê từng yêu cầu và kết quả mong đợi |

## 7.4. Kiểm thử tự động với `pytest` và dữ liệu mô phỏng

Các bài kiểm thử đơn vị, tích hợp và hợp đồng nằm theo từng service và trong `tests/contract/`. Trong image `api`, pytest thu thập 1.524 bài và bỏ chọn 28 bài. Còn 1.496 bài trong tập chạy. Hai tệp NILM cần `sklearn`, xem lệnh chạy tại [hướng dẫn backend](../../../../AGENTS.md). Bộ `text2sql` chạy riêng với `--group text2sql`.

Ngoài kiểm thử tự động, nhóm cung cấp hai script tạo **dữ liệu mô phỏng** phục vụ kiểm thử danh sách dài và hiệu năng giao diện: `services/core/scripts/seed_alerts_demo.py` tạo 240 dòng cảnh báo mô phỏng (`dedup_key` mang tiền tố `sim:`, trạng thái `resolved`) vào database của `energy`, và `services/copilot/scripts/seed_chat_demo.py` tạo 12 hội thoại gồm 240 tin nhắn mô phỏng (tiêu đề bắt đầu bằng `[sim] `) vào database của `copilot`. Cả hai script đảm bảo tính bất biến khi chạy lặp lại (lần chạy thứ hai thêm `0` dòng), hỗ trợ cờ `--purge` để xóa sạch và không tạo thiết bị giả.
