# Triển khai lên một server

Dashboard production và Android dùng API `https://api-wattprint.ript.vn` và Keycloak `https://auth-wattprint.ript.vn`. Quy trình này áp dụng cho một máy Linux có Docker Compose v2, một reverse proxy kết thúc TLS đứng trước (trên server hiện tại là nginx của bên quản lý `ript.vn`, đặt ngoài máy này), với tên miền trỏ về proxy đó. Server hiện tại chạy bản server (`docker-compose.prod.yml`) từ 2026-12-09, với database energy vẫn trong compose (mục "Bản server"); mọi bước dưới đây cũng chạy được từ bản clone sạch trên máy phát triển.

```
Dashboard (Vercel) https://wattprint-dashboard.vercel.app/  và ứng dụng Android (Expo)
      │ gọi API, đăng nhập
Internet ─ proxy TLS ──┬─ auth-wattprint.ript.vn → Keycloak <máy>:21095
                        └─ api-wattprint.ript.vn  → Envoy   <máy>:21093 ─ account, energy, copilot, notification
                                                      (text2sql: không qua Envoy; bản server không publish cổng của nó)
```

Chỉ Envoy (`API_BIND`) và Keycloak (`KEYCLOAK_BIND`) cần được proxy gọi tới. Nếu proxy chạy cùng máy, đặt hai biến này là `127.0.0.1`; nếu proxy ở máy khác (như server hiện tại) phải đặt `0.0.0.0`, và khi đó hạn chế cổng `21093`, `21095` bằng firewall cho riêng địa chỉ của proxy. Bản dev (`docker-compose.yml`) bind cổng database, RabbitMQ, mailpit, text2sql vào `127.0.0.1`; bản server (`docker-compose.prod.yml`, mục dưới) không publish các cổng đó.

`deploy/nginx/` là cấu hình mẫu tham chiếu (cho trường hợp tự chạy nginx cùng máy), server hiện tại không dùng. Mẫu chặn thêm `/admin` và `/realms/master` của Keycloak; nếu proxy thật không chặn thì hai đường dẫn đó công khai. `/docs`, `/redoc`, `/openapi.json` thì Envoy tự trả 404, không phụ thuộc proxy.

## Cấu hình: `.env` (chung) và `.env.prod` (server)

Hai tệp xếp lớp, tệp sau thắng. `.env` giữ bí mật và giá trị dùng chung (mẫu: `.env.example`, mặc định chạy trên localhost). `.env.prod` chỉ giữ giá trị khác theo miền: issuer Keycloak, URL web, CORS, `XFF_TRUSTED_HOPS`, bind cổng (mẫu: `.env.prod.example`, đã điền miền hiện tại). Trên server:

```bash
docker compose --env-file .env --env-file .env.prod up -d
export COMPOSE_ENV_FILES=.env,.env.prod   # hoặc đặt một lần cho cả shell, khỏi gõ cờ mỗi lệnh
export COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml   # bản server (mục dưới): mọi `docker compose` thường đọc cả hai tệp
```

Máy phát triển không có `.env.prod` nên không cần cờ nào. Quên cờ trên server thì Keycloak quay về issuer `localhost` khi container được tạo lại, vì vậy đặt `COMPOSE_ENV_FILES` và `COMPOSE_FILE` trong profile của tài khoản chạy compose. Thiếu `COMPOSE_FILE` thì `docker compose` chỉ đọc `docker-compose.yml`: lệnh cập nhật ở bước 4 dưới đây khởi động một `db` cục bộ với mật khẩu demo và cổng loopback. `deploy/backup.sh` tự đọc `.env` và `.env.prod` nên cron không cần profile. Máy hiện tại vừa phát triển vừa phục vụ miền: giá trị server, cả `COMPOSE_FILE` và `COMPOSE_PROFILES`, nằm chung trong `.env` (compose tự đọc `COMPOSE_*` từ `.env` của thư mục, nên không cần profile shell); tách ra `.env.prod` khi có máy riêng cho server. Miền web trong realm không còn viết cứng: realm lấy `DASHBOARD_URL` khi import lần đầu (realm đã import thì sửa trong admin console).


Sao `.env.example` thành `.env` rồi đặt giá trị thật. Các điểm khác bản dev (phần đặt theo miền nằm ở `.env.prod`):

| Biến | Trên server |
|---|---|
| Mọi `*_PASSWORD` (gồm `ACCOUNT_APP_PASSWORD`, `COPILOT_APP_PASSWORD`, `NOTIFICATION_APP_PASSWORD`, `TEXT2SQL_APP_PASSWORD`, `TEXT2SQL_DB_PASSWORD`, `ANALYTICS_RO_PASSWORD`), `*_SECRET`, `GATEWAY_KEY`, `INTERNAL_SERVICE_KEY` | `openssl rand -hex 32`, mỗi biến một giá trị |
| `RABBITMQ_USER`, `RABBITMQ_PASSWORD` | tài khoản riêng, không dùng `guest` |
| `KEYCLOAK_PUBLIC_URL`, `KEYCLOAK_ISSUER` | `https://auth-wattprint.<miền>/realms/wattprint` (phải trùng URL trình duyệt thấy) |
| `DASHBOARD_URL`, `CORS_ORIGINS` | `https://wattprint-dashboard.vercel.app` cho dashboard production. Phân cách các origin bổ sung bằng dấu phẩy. |
| `SMTP_*` | máy chủ thư thật (mailpit chỉ để thử) |
| `WATTPRINT_LANDING_URL` | `https://<miền landing>`: link "về trang chủ" của giao diện đăng nhập Keycloak (mặc định `http://localhost:11091`) |
| `XFF_TRUSTED_HOPS` | `1` (một proxy phía trước). Để `0` thì mọi người dùng chung một hạn mức tạo khách mobile; đặt cao hơn số proxy thật thì client tự giả được IP |
| `CONSENT_ENFORCED`, `RETENTION_TIERS` | `true` khi dashboard đã hỏi đồng ý |
| `TEXT2SQL_SERVICE_KEY`, `TEXT2SQL_EXPORT_KEY` | hai giá trị khác nhau |
| `CONNECTION_ENCRYPTION_KEY` | khóa Fernet (cách tạo: `.env.example`); giữ một bản cùng nơi với backup |

Keycloak chạy chế độ production sau proxy (`KC_PROXY_HEADERS=xforwarded`); realm cần `sslRequired=all` và redirect URI https (xem [auth/keycloak.md](auth/keycloak.md), mục Hardening).

## Bản server: `docker-compose.prod.yml`

Tệp phủ lên `docker-compose.yml`, bỏ giá trị demo công khai. Mọi lệnh `docker compose` trong tài liệu này (cập nhật, sao lưu, khôi phục) phải thấy cả hai tệp: đặt `COMPOSE_FILE` như mục trên, hoặc gõ `-f docker-compose.yml -f docker-compose.prod.yml` mỗi lần:

```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

| Khác bản demo | Chi tiết (dòng trong `docker-compose.prod.yml`) |
|---|---|
| Bí mật bắt buộc | mọi mật khẩu, khóa và secret dùng `${VAR:?}`; thiếu biến thì compose dừng và in tên biến, không rơi về giá trị demo |
| Database chính ngoài compose | `db` nằm sau profile `local-db`; đặt `DATABASE_URL` (role chủ, cần TimescaleDB) và `COPILOT_DATABASE_URL` (role `wattprint_copilot_ro`). `COPILOT_DB_PASSWORD` phải bằng mật khẩu trong `COPILOT_DATABASE_URL`: migration đặt mật khẩu của role đó từ biến này (`services/core/alembic/versions/20261101_5f0b3c8a1d47_foundation.py:22,54-57`). Tương tự `APP_DB_PASSWORD` và `INGEST_DB_PASSWORD` cho hai role còn lại. Các database nhỏ của account, copilot, notification, text2sql, keycloak vẫn chạy trong compose |
| Cổng | chỉ Envoy (`API_BIND`) và Keycloak (`KEYCLOAK_BIND`), cả hai bắt buộc đặt; cổng database, RabbitMQ, text2sql, mailpit không publish |
| Miền | Đặt `KEYCLOAK_ISSUER` và `KEYCLOAK_PUBLIC_URL` theo miền Keycloak production. Đặt `DASHBOARD_URL` và `CORS_ORIGINS` theo miền dashboard, thay giá trị mẫu trong `.env.prod.example`. `KEYCLOAK_ADMIN_URL` là bắt buộc. |
| Mã nguồn | image mang sẵn mã: không mount thư mục làm việc, không `--reload`; chỉ `dataset/` được mount |
| Thư | mailpit nằm sau profile `dev-mail`; `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, `SMTP_STARTTLS` (notification, Keycloak) và `SMTP_AUTH` (Keycloak) bắt buộc, không rơi về cổng 1025 của mailpit |
| Gateway | `XFF_TRUSTED_HOPS` mặc định `1` (một proxy TLS phía trước), bản dev mặc định `0` |
| Thông báo Android | `notification` gửi FCM HTTP v1 bằng Application Default Credentials cho Firebase `wattprint-8de4f`. Đặt `FCM_PROJECT_ID`, `FCM_CREDENTIALS_HOST_FILE` và đường dẫn ADC trong container `FCM_CREDENTIALS_FILE`. |
| Lệnh compose | đặt `COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml` (mục "Cấu hình"), khỏi gõ hai cờ `-f` |

Kiểm cấu hình mà không khởi động gì: `docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q`. Test `tests/contract/test_prod_compose.py` giữ hai tệp không lệch: mỗi giá trị demo thêm vào `docker-compose.yml` mà tệp prod chưa ghi đè thì test đỏ. Đã chạy thật trên server hiện tại ngày 2026-12-09 (commit `e8b506c`): mọi service healthy, bước 5-7 dưới đây đạt.

Server mà database energy vẫn là container `db` của compose (như server hiện tại): thêm `COMPOSE_PROFILES=local-db` và trỏ hai URL vào container đó, `DATABASE_URL=postgresql+asyncpg://postgres:<POSTGRES_PASSWORD>@db:11096/<POSTGRES_DB>`, `COPILOT_DATABASE_URL=postgresql+asyncpg://wattprint_copilot_ro:<COPILOT_DB_PASSWORD>@db:11096/<POSTGRES_DB>`. Chưa có SMTP thật thì thêm `dev-mail` vào `COMPOSE_PROFILES` và đặt `SMTP_HOST=mailpit`, `SMTP_PORT=1025`, `SMTP_AUTH=false`, `SMTP_STARTTLS=false` (thư vẫn chỉ vào mailpit). `RABBITMQ_DEFAULT_USER` chỉ được đọc khi volume RabbitMQ trống: với volume đã có, tạo tài khoản trước (`docker compose exec -T rabbitmq rabbitmqctl add_user <user> <mật khẩu>`, `set_permissions -p / <user> '.*' '.*' '.*'`, `set_user_tags <user> administrator`) rồi mới đặt `RABBITMQ_USER`, `RABBITMQ_PASSWORD`, nếu không mọi service bị từ chối đăng nhập. Khi `rabbitmqctl list_connections user` chỉ còn tài khoản mới thì xóa `guest` (`rabbitmqctl delete_user guest`): image RabbitMQ cho `guest` nối từ mọi container trong mạng compose. Lần chuyển đầu tạo lại `account-db`, `copilot-db` (overlay bỏ cổng loopback của chúng; volume giữ nguyên) và chạy `seed`, `analytics-setup` một lần (seed chỉ thêm dòng còn thiếu).

## Dựng và kiểm

```bash
docker compose up -d --build
docker compose ps                                 # mọi service healthy
curl -fsS http://127.0.0.1:21093/api/v1/health    # qua Envoy
```

Mỗi service tự chạy `alembic upgrade head` khi khởi động. Lần đầu, nối text2sql với Wattprint: [README](../../services/text2sql/README.md#chạy). Dữ liệu mẫu: README, mục "Nạp nhà demo". Giao diện đăng nhập `wattprint` của Keycloak là jar đã build, nằm trong git (`keycloak/providers/wattprint-keycloak-theme.jar`, 2,7 MB) để clone sạch chạy ngay; thiếu jar thì realm rơi về giao diện gốc. Mã nguồn theme ở repo web, nên sửa theme thì tái tạo jar ở đó (cần Java 21 và Maven):

```bash
cd ../wattprint-nextjs && pnpm install && pnpm --filter keycloak-theme build:jar   # build:jar tự chép jar vào ../wattprint-fastapi/keycloak/providers/ (scripts/install-jar.mjs)
cd ../wattprint-fastapi && git add keycloak/providers/wattprint-keycloak-theme.jar && docker compose up -d --force-recreate keycloak
```

Hook `protect` của sdlc chặn công cụ Edit trên `keycloak/providers/**`: chép jar bằng lệnh shell, không sửa bằng tay. Proxy phải đặt `X-Forwarded-For`, `X-Forwarded-Host`, `X-Forwarded-Proto` (mẫu: `deploy/nginx/`); kiểm Keycloak ghi đúng IP người dùng.

Sửa mã của `account`, `copilot`, `notification`, `text2sql` thì dựng lại image của đúng service: `docker compose up -d --build <tên>`.

## Cập nhật server

1. Ghi lại `git rev-parse HEAD`, `git status` (phải sạch) và `docker compose ps`.
2. `deploy/backup.sh`, rồi kiểm cả sáu `backups/<giờ>/*.dump` đều khác rỗng và không còn thư mục `.partial`. Ổ đĩa cần trống chỗ cho một bản nữa; `backup.sh` đọc `.env` và `.env.prod` như tệp shell, nên giá trị có `$` hay dấu cách phải đặt trong ngoặc kép. Database energy ngoài compose thì script chạy `pg_dump` của máy chủ trên `DATABASE_URL`: cài `postgresql-client` cùng phiên bản chính với server, đặt `PGSSLMODE=require` nếu server bắt TLS.
3. `git pull --ff-only`. Chỉ so các khóa cần (`grep -E '^(KEYCLOAK_PUBLIC_URL|KEYCLOAK_ISSUER|DASHBOARD_URL|WATTPRINT_LANDING_URL|CORS_ORIGINS|XFF_TRUSTED_HOPS|API_BIND|KEYCLOAK_BIND)=' .env`) với `.env.prod.example`, không in cả tệp. `--ff-only` từ chối vì `main` trên GitHub đã bị viết lại (force-push): nếu `git cherry origin/main HEAD` không có dòng `+` thì máy không có commit riêng, chạy `git reset --keep origin/main`. Khóa mới trong `.env.example` cũng chỉ so tên (`grep -oE '^[A-Z_]+=' .env.example`). `ACCOUNT_ADMIN_CLIENT_SECRET` (bắt buộc từ 2026-12-11, thiếu thì mọi lệnh compose dừng): khi Keycloak đang chạy, `bash keycloak/scripts/account-admin-client.sh --write-env` sinh khóa vào `.env` trước lệnh compose đầu tiên rồi tạo client `wattprint-account-admin`; kiểm bằng `--check`.
4. `docker compose config -q && docker compose up -d --build && docker compose up -d --force-recreate envoy`. Envoy phải tạo lại vì chỉ đọc `envoy.yaml` lúc khởi động (gồm route `/api/v1/copilot/actions/{id}/events` không giới hạn 30 giây). Đổi jar theme thì thêm `docker compose up -d --force-recreate keycloak`. Với đợt Wappi actions, triển khai backend trước web và Android: `copilot` tự chạy revision `4c1e8a7d2b95` để tạo `ai.ai_action` và chuyển dữ liệu từ `reply.actions`, còn client cũ không gửi `actions_v1` nên không bị ảnh hưởng.
5. Chờ healthy: `keycloak`, `qdrant` không có healthcheck, kiểm Keycloak bằng `curl http://127.0.0.1:21095/realms/wattprint`. Migration: `select version_num from alembic_version` trong `account-db`, `copilot-db`, `notification-db` (database trùng tên role) và `docker compose exec -T api alembic -c services/core/alembic.ini current`.
6. Kiểm: `/api/v1/health` và `/api/v1/demo/homes` qua miền trả 200; `/docs`, `/redoc`, `/openapi.json`, `//docs` trả 404; `/api/v1/homes` không token trả 401; issuer của `.well-known/openid-configuration` đúng miền; `/api/v1/users/me/account` trả 200 với token của tài khoản thường (khách demo luôn nhận 403 `guest_account`); trang đăng nhập (kèm `code_challenge_method=S256`, thiếu thì Keycloak trả trang lỗi mặc định) tải `login/wattprint/dist`.
7. Realm đã import thì không tự cập nhật. Đọc client đầy đủ (không dùng `--fields`, nó cắt thuộc tính): `docker compose exec -T keycloak sh -c '/opt/keycloak/bin/kcadm.sh config credentials --server http://localhost:11095 --realm master --user admin --password "$KC_BOOTSTRAP_ADMIN_PASSWORD" && /opt/keycloak/bin/kcadm.sh get clients -r wattprint -q clientId=wattprint-web'`; `redirectUris` phải có `<web>/auth/callback`, `post.logout.redirect.uris` có `<web>/sign-in` và `<web>/en/sign-in`.
8. IP khách: gửi `X-Forwarded-For: 9.9.9.9` tới miền auth rồi xem `ipAddress` trong log Keycloak; nếu thấy `9.9.9.9` thì proxy chưa ghi đè header (mẫu `deploy/nginx/` dùng `proxy_set_header X-Forwarded-For $remote_addr`). Server hiện tại ngày 2026-12-09: thấy `9.9.9.9`, chấp nhận vì nhóm không quản lý proxy của `ript.vn` (`docs/debt.md`); bước này coi là đã biết, không chặn cập nhật.

Trước bước 4, khi bản mới có revision `a8d3f6b1c4e7` hoặc revision sau nó xóa bảng legacy khỏi database energy: `api` chạy `alembic upgrade` lúc khởi động, nên phải dump riêng các bảng đó khi `api` còn chạy bản cũ. `backup.sh` ở bước 2 đã có cả database, nhưng một tệp `-t` nhỏ khôi phục nhanh hơn. Với `a8d3f6b1c4e7`: `docker compose exec -T db pg_dump -U $POSTGRES_USER -d $POSTGRES_DB -t public.tb_user_preference -t public.tb_notification_log --no-owner > backups/legacy-$(date +%F).sql`; revision xóa bảng khác thì liệt kê các bảng đó sau `-t`. Revision `c5e9a2d7f1b8` xóa tiếp bảng legacy của account và copilot (danh sách trong `services/core/alembic/versions/updates/20261209_c5e9a2d7f1b8_drop_legacy_account_copilot_tables.py`); cả hai revision đã nằm trong repo, nên bản dựng hiện tại đã xóa các bảng đó khi `api` khởi động. Bản sao lưu hiện có từ trước M5 là `backups/20261203T191109Z/` (2026-12-03, wattprint.dump còn đủ các bảng legacy).

Quay lại: `git checkout --detach <commit cũ>` rồi bước 4. Migration đã chạy không tự lùi (các bản gần đây chỉ thêm cột nên mã cũ vẫn chạy); chỉ khi dữ liệu hỏng mới khôi phục từ `backups/` theo mục dưới.

## Sao lưu

`deploy/backup.sh` dump cả sáu database (energy, account, copilot, notification, text2sql, keycloak) vào `backups/<giờ UTC>/` và giữ 14 bản mới nhất (`KEEP`). Database energy lấy từ container `db` nếu đang chạy, nếu không thì từ `DATABASE_URL` (tên tệp là tên database). Test `tests/contract/test_backup_script.py` chạy script với `docker` và `pg_dump` giả để giữ hai nhánh đó. Chạy hằng đêm bằng cron:

```
17 2 * * *  cd /srv/wattprint-fastapi && bash deploy/backup.sh
```

## Khôi phục

Dùng tệp trong thư mục không có đuôi `.partial`. Database của account, copilot, notification, text2sql, keycloak (database trống đã tạo, service dừng):

```
docker compose exec -T account-db pg_restore -U account -d account --clean --if-exists < backups/<giờ>/account.dump
```

text2sql.dump cần đúng `CONNECTION_ENCRYPTION_KEY` lúc dump. Qdrant không được dump: sau khi khôi phục, index lại bằng `POST /api/v1/ingestion/jobs`.

Database của energy (`db`) là TimescaleDB: phải gọi `timescaledb_pre_restore()` trước và `timescaledb_post_restore()` sau, nếu không bảng hypertable và bảng tổng hợp liên tục hỏng. Khôi phục vào database trống (đã kiểm ngày 2026-12-04 với bản dump thật: 8,9 triệu dòng `tb_reading` và đủ bảng tổng hợp trở lại):

```
docker compose exec -T db psql -U $POSTGRES_USER -d postgres -c 'CREATE DATABASE <tên mới>'
docker compose exec -T db psql -U $POSTGRES_USER -d <tên mới> -c 'CREATE EXTENSION IF NOT EXISTS timescaledb' -c 'SELECT timescaledb_pre_restore()'
docker compose exec -T db pg_restore -U $POSTGRES_USER -d <tên mới> --no-owner < backups/<giờ>/<db>.dump
docker compose exec -T db psql -U $POSTGRES_USER -d <tên mới> -c 'SELECT timescaledb_post_restore()'
```

Với database ngoài compose (bản server), thay `docker compose exec -T db psql -U $POSTGRES_USER -d X` bằng `psql "<URL kiểu libpq của X>"` và `pg_restore -d "<URL>"` chạy trên máy chủ; nếu không có container `db`, các lệnh `docker compose exec -T db` ở trên và lệnh dump bảng legacy ở mục cập nhật đều không dùng được. Rồi trỏ `POSTGRES_DB` hoặc `DATABASE_URL` sang tên mới, hoặc đổi tên database. Chép `backups/` sang máy khác: script không làm việc đó.

## Quyền trong database

Mỗi service riêng (account, copilot, notification, text2sql) có hai role trong database của nó: role chủ sở hữu (`account`, `copilot`, `notification`, `text2sql`) chạy migration, và role `*_app` mà service chạy bằng, chỉ đọc ghi dòng, không tạo hay sửa bảng. Khi khởi động, migration chạy bằng URL `*_MIGRATE_DATABASE_URL` (chủ sở hữu) rồi tạo hoặc cập nhật role `*_app` và cấp quyền cho mọi schema có bảng (`libs/wattprint_common/wattprint_common/db_roles.py`); nhờ đó database cũ cũng nhận role mới ở lần khởi động đầu. Bản dev publish cổng database vào loopback nên script chạy trên máy (`seed_demo_homes`, ...) dùng role chủ sở hữu qua cổng đó. Bản server không publish cổng database của account, copilot, notification, text2sql: chạy script trong container (`docker compose exec <service> ...`), còn database energy là máy chủ ngoài (`DATABASE_URL`).

## Chưa làm

Danh sách đầy đủ ở [debt.md](../debt.md). Liên quan trực tiếp tới triển khai: một CI job cho newman chưa có vì chưa có bộ dữ liệu mẫu nhỏ trong git.
