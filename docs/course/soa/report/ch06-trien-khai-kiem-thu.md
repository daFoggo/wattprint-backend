# Chương 6. Triển khai và kiểm thử

Chương này mô tả cách đóng gói và chạy cả hệ thống, cấu hình qua biến môi trường, CI và bộ kiểm thử Postman.

## 6.1. Đóng gói

Mỗi service có một `Dockerfile` trong thư mục của nó. Cả năm tệp theo cùng một khuôn:

- Image gốc `python:3.14-slim`.
- Cài thư viện bằng `uv sync --locked` từ `uv.lock`, nên bản build nào cũng có đúng phiên bản thư viện như máy lập trình. Riêng PyTorch của image `nilm` cài ngoài `uv.lock`, theo bản cho CPU.
- Chạy bằng người dùng `app` không có quyền root.
- Lệnh khởi động chạy `alembic upgrade head` trên cơ sở dữ liệu của service rồi mới bật `uvicorn` ở cổng 11093.

`services/core/Dockerfile` có thêm tham số `WITH_NILM`. Image của tiến trình `nilm` bật tham số này để cài PyTorch bản CPU. Image của `api`, `insight` và `replay` không cần PyTorch nên nhẹ hơn. `text2sql` cài nhóm thư viện `text2sql` riêng, vì nhóm này xung đột phiên bản `numpy` với nhóm `nilm`, và không image nào cài cả hai nhóm.

## 6.2. Chạy cả hệ thống bằng một lệnh

`docker-compose.yml` khai 22 container:

| Nhóm | Container |
|---|---|
| Cổng và danh tính | `envoy`, `keycloak`, `keycloak-db` |
| `account` | `account`, `account-db` |
| `energy` | `api`, `insight`, `nilm`, `replay`, `db`, `seed` |
| `copilot` | `copilot`, `copilot-db` |
| `notification` | `notification`, `notification-db`, `mailpit` |
| `text2sql` | `text2sql`, `text2sql-worker`, `text2sql-db`, `qdrant`, `analytics-setup` |
| Hạ tầng chung | `rabbitmq` |

Bảng 6.1. Container trong Docker Compose.

Cả hệ thống chạy bằng một lệnh:

```sh
docker compose up -d --wait
```

Lệnh này không cần tệp `.env`. Compose mang sẵn giá trị demo của `.env.example` cho mọi biến, nên một máy mới chỉ cần Docker Compose v2 và khoảng 8 GB RAM trống. Lần chạy đầu, container `seed` nạp một năm số đo của nhà REFIT House 2, và `analytics-setup` nối `text2sql` với bản đọc. Hai container này chạy xong rồi thoát. `replay` và `nilm` chờ `seed` xong mới chạy. Cờ `--wait` giữ lệnh tới khi mọi container có healthcheck báo khỏe.

Sau khi lệnh trả về, `http://localhost:21093/api/v1/health` trả `{"status":"ok"}` qua Envoy, và Keycloak mở ở `http://localhost:21095`. Nhà REFIT House 2 có sẵn tài khoản chủ nhà để đăng nhập thử. Hai nhà mẫu còn lại cần tệp CSV không nằm trong git.

Bản chạy trên máy chủ thật dùng thêm `docker-compose.prod.yml`. Tệp này bắt buộc khai mọi bí mật, nên thiếu một biến thì compose dừng và báo tên biến. Nó tắt Mailpit để gửi thư qua SMTP thật, dùng TimescaleDB bên ngoài thay cho container `db` và không mở cổng của các cơ sở dữ liệu ra máy chủ. Backend chạy ở `https://api-wattprint.ript.vn` và Keycloak ở `https://auth-wattprint.ript.vn`. Ứng dụng web và ứng dụng Android cùng gọi hai địa chỉ này.

## 6.3. Cấu hình qua biến môi trường

Mọi địa chỉ và bí mật đọc từ biến môi trường qua lớp `Settings` của Pydantic trong từng service. Không có địa chỉ service nào viết cứng trong mã.

| Nhóm biến | Ví dụ | Dùng ở |
|---|---|---|
| Địa chỉ service | `ACCOUNT_URL`, `ENERGY_URL`, `COPILOT_URL`, `NOTIFICATION_URL`, `TEXT2SQL_URL` | `ServiceClient` của bên gọi |
| Cơ sở dữ liệu | `DATABASE_URL` và mật khẩu của role chủ sở hữu, role `*_app` | Migration và phục vụ yêu cầu |
| Khóa giữa service | `GATEWAY_KEY`, `INTERNAL_SERVICE_KEY`, `TEXT2SQL_SERVICE_KEY` | Envoy và route nội bộ |
| Hạ tầng | `RABBITMQ_URL`, `SMTP_HOST`, `SMTP_PORT` | Sự kiện và gửi thư |
| Bên ngoài | `OPENROUTER_API_KEY`, `OPENWEATHER_API_KEY` | Mô hình ngôn ngữ, thời tiết |

Bảng 6.2. Biến môi trường chính.

Envoy không đọc biến môi trường. Khi container khởi động, một lệnh `sed` thay các chỗ giữ chỗ như `__GATEWAY_KEY__` trong `envoy.yaml` bằng giá trị thật.

## 6.4. CI

GitHub Actions chạy `.github/workflows/ci.yml` ở mỗi lần đẩy mã lên `main` và ở mỗi pull request. Tệp có ba job, liệt kê ở Bảng 6.3.

| Job | Kiểm tra |
|---|---|
| `lint` | `ruff check`, `ruff format --check`, `check_boundaries.py` (không import chéo giữa module), `check_ownership.py` (không khóa ngoại, câu SQL hay import chéo giữa service) |
| `test` | Toàn bộ pytest của `account`, `energy`, `copilot`, `notification` với container TimescaleDB và RabbitMQ |
| `text2sql` | pytest của `text2sql` trên PostgreSQL 18 và Qdrant |

Bảng 6.3. Các job CI.

Lần chạy 50215371867 ngày 18/12/2026 cho kết quả `1638 passed, 28 skipped` ở job `test` và `398 passed` ở job `text2sql`. Commit `7e462ce` dùng để đo trong báo cáo chỉ khác commit của lần chạy đó ở một tệp tài liệu. Ngoài 28 test bị bỏ qua đó, CI còn loại 29 test có đánh dấu `audit` hoặc `migrations`, vì chúng cần máy chủ kiểm toán riêng hoặc chạy lại toàn bộ migration.

Hai loại test kiểm trực tiếp kiến trúc dịch vụ:

- `tests/contract/test_openapi_contract.py` so OpenAPI của từng service với tệp đã lưu. Đổi một route mà quên xuất lại tệp thì CI đỏ.
- `test_permissions.py` của `account` và `energy` gọi mọi route với bảy vai trò. Bảy vai trò là người chưa đăng nhập, chủ nhà khác, người xem, thành viên mức ngày, thành viên đầy đủ, chủ nhà và quản trị. Mỗi ô của ma trận có một mã trả về mong đợi.

## 6.5. Kiểm thử bằng Postman

Thư mục `docs/course/soa/api/postman` có bốn collection, mỗi collection cho một service đứng sau Envoy. Mỗi collection tự tạo một tài khoản khách ở đầu và đăng xuất ở cuối, nên chạy lại bao nhiêu lần cũng được và không cần tài khoản thật. Mọi yêu cầu đi qua Envoy ở `http://localhost:21093`.

| Collection | Yêu cầu | Kiểm tra | Yêu cầu kiểm mã lỗi 4xx |
|---|---|---|---|
| `account` | 16 | 25 | 9 |
| `energy` | 17 | 26 | 9 |
| `copilot` | 17 | 27 | 11 |
| `notification` | 14 | 18 | 6 |
| Tổng | 64 | 96 | 35 |

Bảng 6.4. Bốn collection Postman.

Newman chạy cả bốn collection ngày 18/12/2026 với kết quả 64 yêu cầu, 96 kiểm tra và 0 lỗi. Đầu ra nằm ở `docs/course/soa/api/newman-run.txt`.

Bảng 6.5 liệt kê các yêu cầu kiểm mã lỗi 4xx, không gồm các yêu cầu chỉ kiểm 200.

| Service | Yêu cầu | Mong đợi |
|---|---|---|
| `account` | Tạo khách không kèm khóa bí mật của web | 403 `demo_forbidden` |
| `account` | Tạo khách cho nhà mẫu không tồn tại | 404 `demo_home_not_found` |
| `account` | Khách tạo mã mời | 403 `home_owner_required` |
| `account` | Khách nhập mã mời | 403 `guest_cannot_join` |
| `account` | Khách xem danh sách thành viên, khách rời nhà | 403 `home_read_only` |
| `account` | Xem danh sách người dùng khi không phải quản trị | 403 `admin_required` |
| `account` | Khách xóa tài khoản | 403 `guest_account` |
| `energy` | Xem thiết bị không thuộc nhà mình | 404 `device_not_found` |
| `energy` | Người xem đổi tên nhà, xóa lịch sử, đánh dấu cảnh báo | 403 `home_read_only` |
| `energy` | Xem kế hoạch khi chưa có, xem kế hoạch của người khác | 404 `plan_not_found` |
| `energy` | Khoảng thời gian có điểm đầu sau điểm cuối | 422 |
| `copilot` | Chat, ghi âm và đọc to khi chưa đồng ý cho Wappi | 403 `consent_required` |
| `copilot` | Mở, đổi tên, xóa hội thoại không tồn tại | 404 `conversation_not_found` |
| `copilot` | Đánh giá câu trả lời không tồn tại | 404 `message_not_found` |
| `copilot` | Gửi tệp âm thanh sai định dạng, gửi bản ghi rỗng | 422 `audio_type_unsupported`, `audio_empty` |
| `notification` | Gửi thư thử khi chưa đồng ý nhận email | 409 `no_email_consent` |
| `notification` | Gửi thư thử không có `Idempotency-Key` | 422 |
| `notification` | Đặt tùy chọn sai giá trị | 422 |
| Cả bốn | Gọi route cần đăng nhập mà không có token | 401 `invalid_credentials` |

Bảng 6.5. Yêu cầu Postman kiểm mã lỗi 4xx.

Postman kiểm hệ thống khi mọi thứ đều chạy. Kịch bản lỗi hạ tầng như tắt service, tắt cơ sở dữ liệu hay tắt RabbitMQ cần dừng container, nên chạy bằng script `fault_m7.sh` và `fault_breaker.sh` (mục 5.5).
