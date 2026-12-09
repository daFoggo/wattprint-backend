# Chương 7. Triển khai và kiểm thử

Chương này trình bày cách đóng gói và vận hành WattPrint bằng Docker Compose ở hai chế độ demo và máy chủ, quy trình CI tự động trên GitHub Actions, kết quả chạy 4 bộ kiểm thử Postman qua cổng Envoy và thống kê kiểm thử tự động `pytest`.

## 7.1. Đóng gói container và `docker compose up` hai chế độ

Đáp ứng M7.

Năm service nghiệp vụ đều có tệp `Dockerfile` độc lập tại `services/core/Dockerfile`, `services/account/Dockerfile`, `services/copilot/Dockerfile`, `services/notification/Dockerfile` và `services/text2sql/Dockerfile`. Toàn bộ hệ thống được gom trong một cấu hình Docker Compose gồm 22 dịch vụ (`docker compose config --services` trả đúng 22 tên): 5 service HTTP, 4 worker nền (`replay`, `insight`, `nilm`, `text2sql-worker`), 2 container khởi tạo (`seed`, `analytics-setup`), 6 cơ sở dữ liệu (`db`, `account-db`, `copilot-db`, `notification-db`, `text2sql-db`, `keycloak-db`), cổng `envoy`, `keycloak`, `rabbitmq`, `qdrant` và `mailpit`.

Chạy lại: `docker compose config --services | Measure-Object -Line` (trên PowerShell, kết quả: `22`).

### 7.1.1. Chế độ demo một lệnh (`docker-compose.yml`)

Chế độ demo dùng trực tiếp tệp gốc `docker-compose.yml` và chạy bằng một lệnh duy nhất:

```bash
docker compose up -d --wait
bash scripts/smoke_up.sh
```

Mọi biến môi trường trong `docker-compose.yml` đều mang sẵn giá trị mặc định khớp với `.env.example` (kiểm tra tự động bởi `tests/contract/test_demo_env.py`), trong đó `CONSENT_ENFORCED` mặc định là `true` để các quy tắc đồng ý hoạt động ngay khi dựng stack (`README.md:14-18`). Bản dựng giao diện đăng nhập Keycloak (`keycloak/providers/wattprint-keycloak-theme.jar`, 2,7 MB) được đưa sẵn vào kho mã để bản clone sạch hiển thị đúng giao diện mà không cần cài Java 21 và Maven (`docs/system/deploy.md:76-81`).

Hai container khởi tạo tự động chạy rồi thoát: `seed` giải nén dữ liệu mẫu REFIT House 2 từ `dataset/archive.zip` (93 MB trong git) cùng mô hình NILM, nạp một năm số đo và tạo sẵn tài khoản demo; `analytics-setup` đăng ký kết nối cho `text2sql`. Hai worker `replay` và `nilm` chờ `seed` hoàn tất mới chạy. Mỗi service tự chạy `alembic upgrade head` bằng role chủ sở hữu khi khởi động, đồng thời tạo hoặc cập nhật role ít quyền `*_app` (`libs/wattprint_common/wattprint_common/db_roles.py`, `docs/system/deploy.md:133`).

Script kiểm khói `scripts/smoke_up.sh` xác nhận 5 service đạt `healthy`, cổng Envoy `21093` hoạt động, tạo khách demo thành công và `GET /api/v1/energy/overview` trả `200`. Trên stack dev đang chạy ngày 09/12/2026, `scripts/smoke_up.sh` qua đủ 10 kiểm tra trong `8 s`, riêng `overview` trả `200` sau `0,079 s` (`docs/work/2026-12-09-course-docs/evidence.md:186`).

Ghi nhận trung thực về phép thử dựng máy sạch (`evidence.md:178-186`): khi thử `git clone` sạch song song với stack dev trên máy ảo Docker giới hạn 8 GB RAM ngày 09/12/2026, `docker compose config` hợp lệ và bước build 22 image (có cache lớp) hoàn tất trong `189 s`, các database và `text2sql` khởi động bình thường, nhưng `rabbitmq` bị báo `unhealthy` (`erl_crash.dump`) rồi Docker Desktop trả lỗi `500` do cạn RAM khi hai stack chạy cùng lúc. Vì vậy thời gian từ lệnh `up` tới `healthy` toàn bộ trên máy sạch vẫn **chưa đo được** và cần chạy lại khi dừng stack dev hoặc cấp trên 8 GB RAM.

### 7.1.2. Chế độ máy chủ (`docker-compose.prod.yml`)

Khi triển khai lên máy chủ thật sau reverse proxy TLS (nginx), quản trị viên dùng tệp phủ `docker-compose.prod.yml` chồng lên `docker-compose.yml` (`docs/system/deploy.md:47-66`):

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
| Miền và proxy | Mặc định `localhost`, `XFF_TRUSTED_HOPS=0` | Mặc định `*.ript.vn`, `wattprint-web.vercel.app`, `XFF_TRUSTED_HOPS=1`, bắt buộc `KEYCLOAK_ADMIN_URL` | `docker-compose.prod.yml:72-75,88-90,98-99` |
| Gửi thư SMTP | Chạy container `mailpit` trên cổng `1025` | Đưa `mailpit` vào profile `dev-mail`; bắt buộc đặt `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_STARTTLS`, `SMTP_AUTH` | `docker-compose.prod.yml:61-63,76-80,120-125` |
| Mã nguồn trong container | `api` mount mã nguồn và bật `--reload` để phát triển | Image mang sẵn mã, bỏ bind mount mã nguồn và bỏ `--reload`, chỉ mount `./dataset:/data:ro` | `docker-compose.prod.yml:108-111,172-189` |

Chạy lại kiểm tra hợp đồng compose: `uv run pytest tests/contract/test_prod_compose.py tests/contract/test_demo_env.py tests/contract/test_backup_script.py -q --noconftest`.

Ghi nhận trung thực: bản máy chủ `docker-compose.prod.yml` mới được xác minh bằng `docker compose config` với bí mật giả và 8 contract test trong `tests/contract/test_prod_compose.py` và `test_demo_env.py`, cùng test cho `deploy/backup.sh` trong `tests/contract/test_backup_script.py`; bản này đã chạy trên máy chủ thật từ ngày 09/12/2026 với cơ sở dữ liệu energy vẫn là container `db` của compose, chưa thử với PostgreSQL ngoài (`docs/system/deploy.md:3,66`).

## 7.2. Quy trình CI tự động

Đáp ứng B4.

Quy trình tích hợp liên tục định nghĩa tại `.github/workflows/ci.yml` và chạy tự động trên mỗi lần `push` vào nhánh `main` hoặc mở `pull_request` (`.github/workflows/ci.yml:3-6`). Quy trình chia thành ba job độc lập chạy trên `ubuntu-latest` với Python 3.14 và `uv`:

1. Job `lint` (`.github/workflows/ci.yml:9-21`): chạy bốn cổng kiểm tra tĩnh gồm `uv run ruff check services libs tests`, `uv run ruff format --check services libs tests`, `uv run python services/core/scripts/check_boundaries.py` (kiểm tra 8 mô-đun trong `core` chỉ import nhau qua `api.py`) và `uv run python services/core/scripts/check_ownership.py` (kiểm tra 0 khóa ngoại, 0 câu SQL, 0 import chéo giữa các service).
2. Job `test` (`.github/workflows/ci.yml:23-64`): dựng hai service container `timescale/timescaledb:2.31.0-pg18` và `rabbitmq:4`, cấu hình `timescaledb.enable_cagg_reorder_groupby = off` rồi chạy toàn bộ `uv run pytest -q` (bỏ qua 2 tệp kiểm thử nhóm sưởi cần `sklearn` thuộc nhóm phụ thuộc `nilm`).
3. Job `text2sql` (`.github/workflows/ci.yml:67-97`): tách riêng vì nhóm phụ thuộc `text2sql` xung đột với `nilm`; dựng `postgres:18-alpine` và `qdrant/qdrant:v1.20.1`, kiểm tra migration bằng `alembic upgrade head && alembic check` rồi chạy `uv run --group text2sql pytest -q -rs services/text2sql/tests`.

Kiểm tra trạng thái CI trên GitHub bằng `gh run list --limit 5` ngày 09/12/2026 cho thấy 5 lần chạy gần nhất trên `main` đều đạt trạng thái `success`. Lần chạy mới nhất trên remote là run `48171174316` hoàn tất lúc `2026-12-08T21:58:32Z` trong `8m32s`. Các commit mới của ngày 09/12/2026 đang nằm trên nhánh `main` cục bộ chưa đẩy lên remote, nhưng bốn lệnh kiểm tra của job `lint` đã chạy trực tiếp trên commit HEAD `3681b9d` và qua toàn bộ: `All checks passed!`, `785 files already formatted`, `module boundaries ok` và `{"fk": 0, "sql": 0, "import": 0}` (`ownership ok`).

Chạy lại: `gh run list --limit 5` và bốn lệnh `lint` ở `.github/workflows/ci.yml:18-21`.

Giới hạn của CI: bộ kiểm thử Postman (Newman) chưa nằm trong CI (`docs/debt.md:110`) vì các collection cần toàn bộ stack 22 container cùng dữ liệu nhà demo đã nạp. Ngoài ra, hệ thống chưa cài công cụ gom log tập trung (như Loki hoặc ELK), chỉ xuất log chuẩn ra stdout của từng container và access log của Envoy (`envoy/envoy.yaml:41-47`).

## 7.3. Kiểm thử hợp đồng API với 4 bộ Postman (Newman)

Đáp ứng M8.

Nhóm xây dựng 4 bộ collection Postman trong `docs/course/soa/api/postman/` tương ứng với 4 service đứng sau cổng Envoy (`account`, `energy`, `copilot`, `notification`), kèm môi trường `local.postman_environment.json` trỏ tới `http://localhost:21093/api/v1`. Mỗi collection tự tạo một tài khoản khách demo ở bước đầu, kiểm tra cả các yêu cầu thành công (`200`, `202`, `204`) và các quy tắc từ chối nghiệp vụ (`401`, `403`, `404`, `409`, `422`), rồi gọi `DELETE /users/me` để dọn sạch tài khoản ở bước cuối.

Bảng 7.2 tổng hợp kết quả chạy 4 bộ Newman ngày 09/12/2026 sau khi dựng lại image với `CONSENT_ENFORCED=true` (`docs/course/soa/api/newman-run.txt`, `docs/course/soa/api/fault-results.md:207-209`).

*Bảng 7.2. Kết quả chạy 4 bộ kiểm thử Postman qua cổng Envoy (`localhost:21093`, `CONSENT_ENFORCED=true`).*

| Bộ collection | Số request | Số assertion | Số lỗi | Thời gian chạy | Độ trễ trung bình (min / max) | Mã lỗi nghiệp vụ kiểm chứng |
|---|---:|---:|---:|---:|---|---|
| `account` | 15 | 23 | 0 | 2,5 s | 88 ms (3 / 768 ms) | `401 invalid_credentials`, `403 demo_forbidden`, `404 demo_home_not_found`, `403 home_owner_required`, `403 guest_cannot_join`, `403 home_read_only`, `403 admin_required` |
| `energy` | 16 | 24 | 0 | 2,6 s | 83 ms (3 / 670 ms) | `401 invalid_credentials`, `404 device_not_found`, `403 home_read_only`, `404 plan_not_found`, `422 unprocessable` |
| `copilot` | 16 | 25 | 0 | 2,5 s | 75 ms (4 / 657 ms) | `401 invalid_credentials`, `403 consent_required`, `404 conversation_not_found`, `404 message_not_found`, `422 audio_type_unsupported`, `422 audio_empty` |
| `notification` | 13 | 16 | 0 | 2,1 s | 80 ms (3 / 635 ms) | `401 invalid_credentials`, `409 no_email_consent`, `422` (thiếu `Idempotency-Key` hoặc giá trị sai) |
| **Tổng cộng** | **60** | **88** | **0** | **9,7 s** | — | Đạt 100% (88/88 assertion xanh) |

Chạy lại (từ `docs/course/soa/api/postman` trên PowerShell): `$env:S = (docker exec btl-wattprint-account printenv WATTPRINT_WEB_CLIENT_SECRET).Trim(); foreach ($s in 'account','energy','copilot','notification') { npx --yes newman run "$s.postman_collection.json" -e local.postman_environment.json --env-var demoSecret=$env:S --color off }`.

So sánh với lần chạy baseline cùng ngày khi `CONSENT_ENFORCED=false` (`baseline-fa.md:89-106`): ở cấu hình tắt, 3 kịch bản kiểm tra đồng ý (6 assertion) bị đỏ vì `copilot` bỏ qua kiểm tra đồng ý chat/giọng nói và `notification` vẫn nhận lệnh gửi thư thử (`202` thay vì `409 no_email_consent`). Sau khi bật `CONSENT_ENFORCED=true` trên cả `api` và `account`, cả 3 kịch bản đồng ý chuyển xanh với 0 lỗi. Danh sách chi tiết từng request nằm ở Phụ lục A.

## 7.4. Kiểm thử tự động với `pytest` và dữ liệu mô phỏng

Đáp ứng M7, M8, B4.

Toàn bộ kiểm thử đơn vị, tích hợp và hợp đồng được tổ chức theo từng service cùng một thư mục chung `tests/contract/`. Bảng 7.3 thống kê số lượng test thu thập thực tế trên commit HEAD `3681b9d` ngày 09/12/2026.

*Bảng 7.3. Thống kê bộ kiểm thử tự động `pytest` theo từng service và nhóm hợp đồng.*

| Thư mục kiểm thử | Số test thu thập | Bị bỏ chọn / bỏ qua | Phạm vi kiểm chứng chính | Nguồn |
|---|---:|---:|---|---|
| `services/account/tests` | 151 | 0 | JWT, khách demo, mời thành viên, đồng ý, saga xóa tài khoản | `pytest --collect-only` trên HEAD |
| `services/core/tests` | 935 | 23 deselected | Năng lượng, hóa đơn, dự báo, cảnh báo, kế hoạch, NILM, migration (`13 passed`), seed mô phỏng, demo DLQ | `pytest --collect-only` trên HEAD |
| `services/copilot/tests` | 148 | 0 | Wappi chat SSE, công cụ, bộ lọc PII, đồng ý, RAG, seed chat mô phỏng | `pytest --collect-only` trên HEAD |
| `services/notification/tests` | 58 | 0 | Consumer RabbitMQ idempotent, gửi hai pha, backoff SMTP, trạng thái `DEAD` | `pytest --collect-only` trên HEAD |
| `tests/contract` | 70 | 0 | Khớp tệp OpenAPI 5 service, `docker-compose.prod.yml`, `.env.example`, `backup.sh`, schema widget | `pytest --collect-only` trên HEAD |
| Tổng trong container `api` | **1 360** | 25 deselected (tổng 1 385) | Bỏ qua 2 tệp `test_nilm_heating_*.py` do thiếu `sklearn` trong image `api` | `pytest --collect-only` trên HEAD |
| `services/text2sql/tests` | **398** | 18 skipped (380 passed) | Chạy riêng với `--group text2sql`, gồm hợp đồng OpenAPI 64 operation và đồng bộ bản đọc | `evidence.md:127` |

Chạy lại đếm tổng test trong container `api`: `docker compose exec -T api pytest --collect-only -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py`. Chạy lại bộ `text2sql`: `uv run --group text2sql pytest -q -rs services/text2sql/tests` (cần PostgreSQL và Qdrant, sau đó chạy `uv sync` để khôi phục môi trường mặc định).

Ngoài kiểm thử tự động, nhóm cung cấp hai script tạo **dữ liệu mô phỏng** phục vụ kiểm thử danh sách dài và hiệu năng giao diện (`evidence.md:129-147`): `services/core/scripts/seed_alerts_demo.py` tạo 240 dòng cảnh báo mô phỏng (`dedup_key` mang tiền tố `sim:`, trạng thái `resolved`) vào database của `energy`, và `services/copilot/scripts/seed_chat_demo.py` tạo 12 hội thoại gồm 240 tin nhắn mô phỏng (tiêu đề bắt đầu bằng `[sim] `) vào database của `copilot`. Cả hai script đảm bảo tính bất biến khi chạy lặp lại (lần chạy thứ hai thêm `0` dòng), hỗ trợ cờ `--purge` để xóa sạch và không tạo thiết bị giả.
