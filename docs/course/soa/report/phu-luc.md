# Phụ lục

Phụ lục tổng hợp chi tiết 4 bộ kiểm thử Postman, hướng dẫn chạy hệ thống và tái lập số liệu, cùng danh mục 5 tệp OpenAPI của hệ thống (cập nhật ngày 09/12/2026).

## Phụ lục A. Bảng chi tiết 4 bộ kiểm thử Postman

Đáp ứng M8.

Toàn bộ 60 request dưới đây nằm trong `docs/course/soa/api/postman/{account,energy,copilot,notification}.postman_collection.json`, chạy qua cổng Envoy `http://localhost:21093/api/v1` với `CONSENT_ENFORCED=true` (kết quả 88/88 assertion xanh lưu tại `docs/course/soa/api/newman-run.txt`).

*Bảng A.1. Danh sách request trong 4 bộ collection Postman.*

| Bộ | # | Tên ca kiểm thử | Method và đường dẫn | Kỳ vọng (`status`, `code`) |
|---|---:|---|---|---|
| `account` | 1 | `health` | `GET /api/v1/health` | `200` |
| `account` | 2 | `demo homes` | `GET /api/v1/demo/homes` | `200` |
| `account` | 3 | `guest without secret` | `POST /api/v1/demo/homes/2/guest` | `403`, `demo_forbidden` |
| `account` | 4 | `guest missing demo home` | `POST /api/v1/demo/homes/999/guest` | `404`, `demo_home_not_found` |
| `account` | 5 | `no token` | `GET /api/v1/users/me` | `401`, `invalid_credentials` |
| `account` | 6 | `setup: demo guest` | `POST /api/v1/demo/homes/2/guest` | `200` |
| `account` | 7 | `me` | `GET /api/v1/users/me` | `200` |
| `account` | 8 | `my consents` | `GET /api/v1/users/me/consents` | `200` |
| `account` | 9 | `what left WattPrint` | `GET /api/v1/users/me/outbound` | `200` |
| `account` | 10 | `guest invites` | `POST /api/v1/homes/current/invites` | `403`, `home_owner_required` |
| `account` | 11 | `guest joins by code` | `POST /api/v1/homes/invites/accept` | `403`, `guest_cannot_join` |
| `account` | 12 | `guest lists members` | `GET /api/v1/homes/current/members` | `403`, `home_read_only` |
| `account` | 13 | `guest leaves` | `DELETE /api/v1/homes/current/membership` | `403`, `home_read_only` |
| `account` | 14 | `users list without admin` | `GET /api/v1/users` | `403`, `admin_required` |
| `account` | 15 | `cleanup: delete guest` | `DELETE /api/v1/users/me` | `204` hoặc `202` |
| `energy` | 1 | `setup: demo guest` | `POST /api/v1/demo/homes/2/guest` | `200` |
| `energy` | 2 | `provinces` | `GET /api/v1/homes/provinces` | `200` |
| `energy` | 3 | `my home` | `GET /api/v1/homes/current` | `200` |
| `energy` | 4 | `overview` | `GET /api/v1/energy/overview` | `200` |
| `energy` | 5 | `devices` | `GET /api/v1/energy/devices` | `200` |
| `energy` | 6 | `bill history` | `GET /api/v1/billing/history` | `200` |
| `energy` | 7 | `alerts` | `GET /api/v1/insights/alerts` | `200` |
| `energy` | 8 | `no token` | `GET /api/v1/energy/overview` | `401`, `invalid_credentials` |
| `energy` | 9 | `device of no home` | `GET /api/v1/energy/devices/00000000-...` | `404`, `device_not_found` |
| `energy` | 10 | `viewer renames home` | `PATCH /api/v1/homes/current` | `403`, `home_read_only` |
| `energy` | 11 | `viewer erases history` | `DELETE /api/v1/homes/current/history` | `403`, `home_read_only` |
| `energy` | 12 | `viewer marks alert` | `PATCH /api/v1/insights/alerts/00000000-...` | `403`, `home_read_only` |
| `energy` | 13 | `no running plan` | `GET /api/v1/insights/plans/current` | `404`, `plan_not_found` |
| `energy` | 14 | `plan of no one` | `GET /api/v1/insights/plans/00000000-...` | `404`, `plan_not_found` |
| `energy` | 15 | `window backwards` | `GET /api/v1/energy/series?since=...&until=...` | `422`, `unprocessable` |
| `energy` | 16 | `cleanup: delete guest` | `DELETE /api/v1/users/me` | `204` hoặc `202` |
| `copilot` | 1 | `setup: demo guest` | `POST /api/v1/demo/homes/2/guest` | `200` |
| `copilot` | 2 | `no token` | `GET /api/v1/copilot/conversations` | `401`, `invalid_credentials` |
| `copilot` | 3 | `consent wappi=False` | `PUT /api/v1/users/me/consents/wappi` | `200` |
| `copilot` | 4 | `speak without consent` | `POST /api/v1/copilot/voice/speak` | `403` |
| `copilot` | 5 | `chat without consent` | `POST /api/v1/copilot/chat` | `403`, `consent_required` |
| `copilot` | 6 | `voice without consent` | `POST /api/v1/copilot/voice/transcribe` | `403`, `consent_required` |
| `copilot` | 7 | `my conversations` | `GET /api/v1/copilot/conversations` | `200` |
| `copilot` | 8 | `missing conversation` | `GET /api/v1/copilot/conversations/00000000-...` | `404`, `conversation_not_found` |
| `copilot` | 9 | `rename missing conv` | `PATCH /api/v1/copilot/conversations/00000000-...` | `404`, `conversation_not_found` |
| `copilot` | 10 | `delete missing conv` | `DELETE /api/v1/copilot/conversations/00000000-...` | `404`, `conversation_not_found` |
| `copilot` | 11 | `rate missing answer` | `PUT /api/v1/copilot/messages/00000000-.../feedback` | `404`, `message_not_found` |
| `copilot` | 12 | `consent wappi=True` | `PUT /api/v1/users/me/consents/wappi` | `200` |
| `copilot` | 13 | `unsupported audio` | `POST /api/v1/copilot/voice/transcribe` | `422`, `audio_type_unsupported` |
| `copilot` | 14 | `empty recording` | `POST /api/v1/copilot/voice/transcribe` | `422`, `audio_empty` |
| `copilot` | 15 | `delete all conversations` | `DELETE /api/v1/copilot/conversations` | `204` |
| `copilot` | 16 | `cleanup: delete guest` | `DELETE /api/v1/users/me` | `204` hoặc `202` |
| `notification` | 1 | `setup: demo guest` | `POST /api/v1/demo/homes/2/guest` | `200` |
| `notification` | 2 | `no token` | `GET /api/v1/notifications` | `401`, `invalid_credentials` |
| `notification` | 3 | `prefs without token` | `GET /api/v1/users/me/preferences` | `401`, `invalid_credentials` |
| `notification` | 4 | `my preferences` | `GET /api/v1/users/me/preferences` | `200` |
| `notification` | 5 | `change preference` | `PATCH /api/v1/users/me/preferences` | `200` |
| `notification` | 6 | `bad preference` | `PATCH /api/v1/users/me/preferences` | `422` |
| `notification` | 7 | `my notifications` | `GET /api/v1/notifications` | `200` |
| `notification` | 8 | `consent email=False` | `PUT /api/v1/users/me/consents/email` | `200` |
| `notification` | 9 | `test mail no consent` | `POST /api/v1/notifications/test` | `409`, `no_email_consent` |
| `notification` | 10 | `test mail no Idemp-Key` | `POST /api/v1/notifications/test` | `422` |
| `notification` | 11 | `consent email=True` | `PUT /api/v1/users/me/consents/email` | `200` |
| `notification` | 12 | `test mail queued` | `POST /api/v1/notifications/test` | `202` |
| `notification` | 13 | `cleanup: delete guest` | `DELETE /api/v1/users/me` | `204` hoặc `202` |

## Phụ lục B. Hướng dẫn chạy hệ thống và tái lập số liệu

Đáp ứng M7, M8.

Yêu cầu môi trường: Docker kèm Compose v2, ít nhất 8 GB RAM trống cho Docker, `uv` và Python 3.14 để chạy các lệnh kiểm tra cục bộ (`README.md:109-111`).

### B.1. Dựng nhanh chế độ demo và tài khoản mẫu

```bash
git clone https://github.com/daFoggo/wattprint-backend wattprint-fastapi
cd wattprint-fastapi
docker compose up -d --wait
bash scripts/smoke_up.sh
```

Cổng truy cập cục bộ (`README.md:20-26`): Envoy API `http://localhost:21093/api/v1/health`, Keycloak `http://localhost:21095`, Mailpit `http://localhost:21099`, RabbitMQ UI `http://localhost:21100` (loopback), quản trị `text2sql` `http://localhost:21101` (loopback).

Tài khoản demo tạo sẵn (mật khẩu chung `Demo-Wattprint-2026!`, `README.md:27-36`):

- Chủ nhà (`owner`): `refit.house2@wattprint.local`
- Thành viên xem đủ giờ (`member`, `detail=full`): `refit.house2.member@wattprint.local`
- Thành viên chỉ xem theo ngày (`member`, `detail=daily`): `refit.house2.daily@wattprint.local`
- Quản trị app (realm `wattprint`, role `admin`): `admin` / `Demo-Admin-2026!`
- Console Keycloak (realm `master`): `admin` / `demo-keycloak-admin-pw`
- Khách xem (`viewer`): tạo động qua `POST /api/v1/demo/homes/2/guest/mobile` (hết hạn sau 24 giờ).

### B.2. Chạy chế độ máy chủ và sao lưu

```bash
cp .env.example .env && cp .env.prod.example .env.prod
# Điền bí mật thật vào .env và tên miền vào .env.prod
docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
bash deploy/backup.sh
```

### B.3. Lệnh tái lập thí nghiệm lỗi, Postman và kiểm thử

```powershell
# Kiểm tra tĩnh, ranh giới mô-đun và sở hữu dữ liệu
uv run ruff check services libs tests
uv run ruff format --check services libs tests
uv run python services/core/scripts/check_boundaries.py
uv run python services/core/scripts/check_ownership.py

# Đếm và chạy pytest trong container api
docker compose exec -T api pytest -q --ignore=services/core/tests/test_nilm_heating_context.py --ignore=services/core/tests/test_nilm_heating_groups.py

# Thí nghiệm lỗi dừng service qua Envoy và breaker khi pause container
$env:MSYS_NO_PATHCONV='1'
& "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_m7.sh energy
& "C:\Program Files\Git\bin\bash.exe" docs/course/soa/api/fault_breaker.sh energy

# Minh họa hàng đợi chết (DLQ) và dọn sạch sau khi demo
docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq'
docker compose exec -T api sh -c 'cd services/core && python -m scripts.demo_dlq --cleanup'

# Chạy 4 bộ Postman bằng Newman (cổng 21093)
$env:S = (docker exec btl-wattprint-account printenv WATTPRINT_WEB_CLIENT_SECRET).Trim()
Push-Location docs/course/soa/api/postman
foreach ($s in 'account','energy','copilot','notification') {
  npx --yes newman run "$s.postman_collection.json" -e local.postman_environment.json --env-var demoSecret=$env:S --color off
}
Pop-Location
```

## Phụ lục C. Danh mục tệp và endpoint OpenAPI của 5 service

Đáp ứng M3.

Cổng Envoy chủ ý trả `404` cho `/docs`, `/redoc` và `/openapi.json` (`envoy/envoy.yaml:151-152`). Toàn bộ đặc tả OpenAPI được xuất tĩnh bằng `services/core/scripts/export_openapi.py` vào thư mục `docs/course/soa/api/` và kiểm tra khớp mã nguồn bởi `tests/contract/test_openapi_contract.py` và `services/text2sql/tests/test_openapi_contract.py`.

*Bảng C.1. Tổng hợp 5 tệp OpenAPI của hệ thống (tổng 130 operation, gồm 125 endpoint nghiệp vụ và 5 endpoint `/health`).*

| Service | Tệp OpenAPI | Tổng số op (không tính `/health`) | Các nhóm endpoint chính |
|---|---|---:|---|
| `account` | `docs/course/soa/api/openapi-account.json` | 19 (18) | Hồ sơ và đồng ý (`/users/me`, `/users/me/consents`, `/users/me/outbound`, `/users`), khách demo (`/demo/homes`, `/demo/homes/{key}/view`, `/guest`, `/guest/mobile`, `/guest/refresh`, `/guest/logout`), lời mời và thành viên (`/homes/current/invites`, `/homes/invites/accept`, `/homes/current/members`, `/membership`) |
| `energy` | `docs/course/soa/api/openapi-energy.json` | 31 (30) | Nhà và quyền riêng tư (`/homes/current`, `/privacy`, `/history`, `/provinces`), năng lượng (`/energy/overview`, `/series`, `/stream`, `/devices`, `/devices/{id}`, `/activity`, `/weather`, `/expected`), hóa đơn (`/billing/current`, `/history`, `/forecast`, `/devices/forecast`), cảnh báo, kế hoạch và theo dõi (`/insights/alerts`, `/cohort`, `/plans`, `/watches`) |
| `copilot` | `docs/course/soa/api/openapi-copilot.json` | 11 (10) | Trò chuyện SSE (`/copilot/chat`), hội thoại (`/copilot/conversations`, `/{id}` GET/PATCH/DELETE), đánh giá câu trả lời (`/copilot/messages/{id}/feedback`), giọng nói qua OpenRouter (`/copilot/voice/transcribe`, `/copilot/voice/speak`, `/copilot/messages/{id}/speech`) |
| `notification` | `docs/course/soa/api/openapi-notification.json` | 5 (4) | Tùy chọn thông báo (`/users/me/preferences` GET/PATCH), danh sách thông báo (`/notifications` GET), gửi thư thử (`/notifications/test` POST với `Idempotency-Key`) |
| `text2sql` | `docs/course/soa/api/openapi-text2sql.json` | 64 (63) | Chia theo 9 tag: `business-model` (14), `expert-rule-management` (10), `glossary-management` (9), `text2sql` (8), `database-connections` (7), `data-dictionary` (6), `metric-management` (5), `database-metadata` (4), `system` (1). Mọi route đều khai báo `401`, `422`, `503` |

Chạy lại xuất OpenAPI: `uv run python services/core/scripts/export_openapi.py` và `uv run --group text2sql python services/core/scripts/export_openapi.py text2sql` (sau đó chạy `uv sync`).
