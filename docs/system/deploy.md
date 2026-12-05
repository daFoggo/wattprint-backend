# Triển khai lên một server

Giả định: một máy Linux có Docker Compose v2, nginx kết thúc TLS, tên miền đã trỏ về máy. Chưa có môi trường thật nào được dựng theo tài liệu này; mọi bước dưới đây chạy được từ bản clone sạch trên máy phát triển.

```
Internet ─ nginx (TLS) ─┬─ wattprint.ptitai.org      → web  127.0.0.1:11081 (repo wattprint-nextjs)
                        ├─ auth.wattprint.ptitai.org → Keycloak 127.0.0.1:21095
                        └─ api.wattprint.ptitai.org  → Envoy   127.0.0.1:21093 ─ account, energy, copilot, notification
                                                      (text2sql: không qua Envoy; API quản trị 127.0.0.1:21101)
```

Chỉ Envoy, Keycloak và web nghe trên loopback cho nginx. Cổng database, RabbitMQ, mailpit chỉ bind `127.0.0.1` (`docker-compose.yml`). Không cổng nào mở ra mạng ngoài.

## Cấu hình: toàn bộ ở `.env`

Sao `.env.example` thành `.env` rồi đặt giá trị thật. Các điểm khác bản dev:

| Biến | Trên server |
|---|---|
| Mọi `*_PASSWORD` (gồm `ACCOUNT_APP_PASSWORD`, `COPILOT_APP_PASSWORD`, `NOTIFICATION_APP_PASSWORD`, `TEXT2SQL_APP_PASSWORD`, `TEXT2SQL_DB_PASSWORD`, `ANALYTICS_RO_PASSWORD`), `*_SECRET`, `GATEWAY_KEY`, `INTERNAL_SERVICE_KEY` | `openssl rand -hex 32`, mỗi biến một giá trị |
| `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | tài khoản riêng, không dùng `guest` |
| `KEYCLOAK_PUBLIC_URL`, `KEYCLOAK_ISSUER` | `https://auth.<miền>/realms/wattprint` (phải trùng URL trình duyệt thấy) |
| `DASHBOARD_URL`, `CORS_ORIGINS` | `https://<miền web>` |
| `SMTP_*` | máy chủ thư thật (mailpit chỉ để thử) |
| `XFF_TRUSTED_HOPS` | `1` (sau nginx). Để `0` thì mọi người dùng chung một hạn mức tạo khách mobile; đặt cao hơn số proxy thật thì client tự giả được IP |
| `CONSENT_ENFORCED`, `RETENTION_TIERS` | `true` khi dashboard đã hỏi đồng ý |
| `TEXT2SQL_SERVICE_KEY`, `TEXT2SQL_EXPORT_KEY` | hai giá trị khác nhau |
| `CONNECTION_ENCRYPTION_KEY` | khóa Fernet (cách tạo: `.env.example`); giữ một bản cùng nơi với backup |

Keycloak chạy chế độ production sau proxy (`KC_PROXY_HEADERS=xforwarded`); realm cần `sslRequired=all` và redirect URI https (xem [auth/keycloak.md](auth/keycloak.md), mục Hardening).

## Dựng và kiểm

```bash
docker compose up -d --build
docker compose ps                                 # mọi service healthy
curl -fsS http://127.0.0.1:21093/api/v1/health    # qua Envoy
```

Mỗi service tự chạy `alembic upgrade head` khi khởi động. Lần đầu, nối text2sql với Wattprint: [README](../../services/text2sql/README.md#chạy). Dữ liệu mẫu: README, mục "Nạp nhà demo". nginx: `sudo deploy/nginx/apply.sh` (xin chứng chỉ Let's Encrypt, nạp ba site). Sau đó kiểm Keycloak ghi đúng IP người dùng (`X-Forwarded-For` do nginx đặt).

Sửa mã của `account`, `copilot`, `notification`, `text2sql` thì dựng lại image của đúng service: `docker compose up -d --build <tên>`.

## Sao lưu

`deploy/backup.sh` dump cả sáu database (energy, account, copilot, notification, text2sql, keycloak) vào `backups/<giờ UTC>/` và giữ 14 bản mới nhất (`KEEP`). Chạy hằng đêm bằng cron:

```
17 2 * * *  cd /srv/wattprint-fastapi && ./deploy/backup.sh
```

## Khôi phục

Dùng tệp trong thư mục không có đuôi `.partial`. Database của account, copilot, notification, text2sql, keycloak (database trống đã tạo, service dừng):

```
docker compose exec -T account-db pg_restore -U account -d account --clean --if-exists < backups/<giờ>/account.dump
```

`text2sql.dump` cần đúng `CONNECTION_ENCRYPTION_KEY` lúc dump. Qdrant không được dump: sau khi khôi phục, index lại bằng `POST /api/v1/ingestion/jobs`.

Database của energy (`db`) là TimescaleDB: phải gọi `timescaledb_pre_restore()` trước và `timescaledb_post_restore()` sau, nếu không bảng hypertable và bảng tổng hợp liên tục hỏng. Khôi phục vào database trống (đã kiểm ngày 2026-12-04 với bản dump thật: 8,9 triệu dòng `tb_reading` và đủ bảng tổng hợp trở lại):

```
docker compose exec -T db psql -U $POSTGRES_USER -d postgres -c 'CREATE DATABASE <tên mới>'
docker compose exec -T db psql -U $POSTGRES_USER -d <tên mới> -c 'CREATE EXTENSION IF NOT EXISTS timescaledb' -c 'SELECT timescaledb_pre_restore()'
docker compose exec -T db pg_restore -U $POSTGRES_USER -d <tên mới> --no-owner < backups/<giờ>/<db>.dump
docker compose exec -T db psql -U $POSTGRES_USER -d <tên mới> -c 'SELECT timescaledb_post_restore()'
```

Rồi trỏ `POSTGRES_DB` sang tên mới hoặc đổi tên database. Chép `backups/` sang máy khác: script không làm việc đó.

## Quyền trong database

Mỗi service riêng (account, copilot, notification, text2sql) có hai role trong database của nó: role chủ sở hữu (`account`, `copilot`, `notification`, `text2sql`) chạy migration, và role `*_app` mà service chạy bằng, chỉ đọc ghi dòng, không tạo hay sửa bảng. Khi khởi động, migration chạy bằng URL `*_MIGRATE_DATABASE_URL` (chủ sở hữu) rồi tạo hoặc cập nhật role `*_app` và cấp quyền cho mọi schema có bảng (`libs/wattprint_common/wattprint_common/db_roles.py`); nhờ đó database cũ cũng nhận role mới ở lần khởi động đầu. Script chạy trên máy (`seed_demo_homes`, ...) dùng role chủ sở hữu qua cổng loopback.

## Chưa làm

Danh sách đầy đủ ở [debt.md](../debt.md). Liên quan trực tiếp tới triển khai: bản cũ của bảng account, copilot còn trong database energy (dọn sau một tuần chạy ổn, cần chủ repo duyệt); một CI job cho newman chưa có vì chưa có bộ dữ liệu mẫu nhỏ trong git.
