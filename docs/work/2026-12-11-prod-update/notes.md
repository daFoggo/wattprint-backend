# Cập nhật server prod lên `a8c2200` (2026-12-11)

Server: stack `btl-wattprint` chạy từ `/home/dung/wattprint-backend` (`COMPOSE_FILE` có `docker-compose.prod.yml`, `COMPOSE_PROFILES=local-db`).

| | Trước | Sau |
|---|---|---|
| Commit | `95c5aee` | `a8c2200` |
| account-db | revision trước `b7e3c1a84d20` | `b7e3c1a84d20` |
| notification-db | revision trước `7f4c2a8e9b10` | `7f4c2a8e9b10` |
| copilot-db | `9d5f3b82c4e7` | `9d5f3b82c4e7` |
| core (energy) | `c5e9a2d7f1b8` (head) | `c5e9a2d7f1b8` (head) |
| Keycloak | 26.2 | 26.4.7 |

Backup: `backups/20261211T092729Z/`, đủ 6 tệp `.dump`, không còn `.partial`.

Khóa thêm vào `.env`: `CONSENT_ENFORCED`, `ACCOUNT_ADMIN_CLIENT_SECRET`. Chưa thêm `FCM_PROJECT_ID`, `FCM_CREDENTIALS_HOST_FILE`: máy không có tệp ADC, cũng không có `gcloud`, nên push tắt. SMTP đã là máy chủ thật từ trước, giữ nguyên.

## Lỗi 1: `account-admin-client.sh --write-env` không chạy được trên bản prod

- Hiện tượng: `--write-env` và `--check` đều dừng với `required variable ACCOUNT_ADMIN_CLIENT_SECRET is missing a value`.
- Nguyên nhân gốc: lệnh `kcadm config credentials` đầu tiên chạy `docker compose exec`. Overlay prod khai báo `${ACCOUNT_ADMIN_CLIENT_SECRET:?}`, nên compose từ chối mọi lệnh khi `.env` chưa có khóa. Phần sinh khóa nằm sau lệnh đó nên không bao giờ được chạy.
- Sửa: đưa phần tìm python và phần sinh, ghi khóa lên trước lệnh `kcadm` đầu tiên. Test `tests/contract/test_account_admin_client_script.py` dùng một `docker` giả, từ chối như compose prod.

## Lỗi 2: tài liệu kiểm sau cập nhật

- `docs/system/deploy.md`, mục "Cập nhật server", chưa nhắc khóa `ACCOUNT_ADMIN_CLIENT_SECRET` và client `wattprint-account-admin`: đã thêm vào bước 3.
- Kiểm `/api/v1/users/me/account` bằng token khách demo luôn trả 403 `guest_account` (dependency `RealUser`, đúng thiết kế). Bước 6 giờ ghi rõ phải dùng tài khoản thường.

## Smoke test qua `https://api-wattprint.ript.vn`

- Không token: `/api/v1/health` 200, `/api/v1/demo/homes` 200; `/docs`, `/redoc`, `/openapi.json`, `//docs` đều 404; `/api/v1/homes` 401.
- Issuer: `https://auth-wattprint.ript.vn/realms/wattprint`.
- Khách demo (luồng mobile): `/api/v1/notifications` 200; `/users/me/account` 403 `guest_account`, đúng thiết kế.
- Tài khoản thường tạm (tạo qua Admin API, lấy token bằng password grant của `wattprint-web`):
  - `GET /users/me/account` 200, nên client `wattprint-account-admin` hoạt động.
  - `GET /notifications` 200.
  - `POST /users/password-reset` 202.
  - `POST /notifications/test` 409 `no_email_consent`, không có 5xx.
- Dọn dẹp:
  - Tài khoản thường: xóa bằng `DELETE /users/me`, kèm token step-up cấp bằng `step_up.issue_token` trong container account. Token password grant không có `auth_time`, và mã gửi tới `example.invalid` thì không nhận được.
  - Khách demo: đặt `expires_at = now()` để `sweep_guests` xóa trong Keycloak và trong database.
- Log 15 phút của account, notification, api, envoy: không có lỗi.

## Đổi khóa `ACCOUNT_ADMIN_CLIENT_SECRET` (sau R1)

- Lý do: khóa đầu tiên lấy từ một tệp handoff dán vào thư mục gốc, chưa bị ignore. Tệp đó lọt vào gói review, và gói review được ghi vào `/tmp` dùng chung với quyền `rw-rw-r--`.
- Đã làm:
  - Xóa tệp handoff và gói review.
  - Để trống khóa, chạy `account-admin-client.sh --write-env` để sinh khóa mới và cập nhật client.
  - Chạy `docker compose up -d --force-recreate account api`.
- Kết quả: token client-credentials với khóa mới trả 200 qua miền auth; `account` và `api` healthy.
- Review: R1 (sonnet) có 1 Must fix (tệp chứa khóa), đã xử lý như trên. 1 Minor (test chưa phủ nhánh thay khóa rỗng) đã ghi vào `docs/debt.md`.
