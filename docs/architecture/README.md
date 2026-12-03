# Kiến trúc WattPrint

Tài liệu này mô tả kiến trúc đang chạy của backend WattPrint: các container, đường đi của dữ liệu và các tác vụ nền. Mọi câu đã đối chiếu với `docker-compose.yml`, `app/main.py` và các file `worker.py` ngày 02/12/2026.

Backend là một ứng dụng FastAPI theo mô-đun (modular monolith). Ba container `replay`, `insight`, `nilm` chạy mã của cùng repo và dùng chung một TimescaleDB (`db`); `account`, `copilot` và `notification` mỗi service một database riêng (`account-db`, `copilot-db`, `notification-db`). Chỉ Text2SQL là dịch vụ độc lập, nằm ở repo `wattprint-agent`. Envoy là cổng vào duy nhất từ M1 (sơ đồ container bên dưới chưa vẽ lại: nợ, `docs/debt.md`); RabbitMQ (từ M2) chuyển sự kiện tới service notification, nơi gửi mọi thư và tin Telegram. Kiến trúc đích (năm service, năm database, Envoy, RabbitMQ) và lộ trình triển khai: [target.md](target.md).

## Sơ đồ container

![Web và app Expo đăng nhập qua Keycloak rồi gọi api; api xác thực bằng JWKS, ghi TimescaleDB, gọi Text2SQL bằng token phạm vi và gọi dịch vụ ngoài; ba worker ghi cùng database](../diagrams/architecture-containers.svg)

*Hình 1. Client, api, Keycloak, Text2SQL, worker và database.*

![Worker replay, nilm, insight và api cùng ghi vào một TimescaleDB, insight và api phát sự kiện (cảnh báo, NILM chậm, phản hồi xấu) qua outbox, service notification gửi thư và Telegram, LLM và thời tiết](../diagrams/architecture-workers.svg)

*Hình 2. Ba worker và api dùng chung một database (sơ đồ chưa vẽ lại cho các service đã tách: nợ, `docs/debt.md`).*

| Khối | Việc làm | Nguồn |
|---|---|---|
| `api` | Router của 7 mô-đun dưới `/api/v1` (mô-đun `ops` đăng ký router rỗng) cùng `/health`, kiểm tra token Keycloak, phân quyền theo nhà. Chạy `alembic upgrade head` trước khi bật uvicorn. Có hai luồng SSE: `/energy/stream` và `/copilot/chat` | `app/main.py:36-47`, `docker-compose.yml:121-159` |
| `copilot` | Wappi: vòng lặp LLM, hội thoại, tài liệu; số liệu lấy từ `api` qua `/internal/tools/*`. Envoy chuyển `/api/v1/copilot/*` tới đây (luồng SSE `/copilot/chat`). Database riêng `copilot-db` | `services/copilot/Dockerfile`, `docker-compose.yml` |
| `replay` | Đọc CSV REFIT của nhà demo, ghi vào `tb_reading` qua `ops.ingest_readings` mỗi 5 giây | `scripts/replay_refit.py`, `docker-compose.yml:161-177` |
| `insight` | Chạy các tác vụ trong bảng dưới. Mỗi tác vụ giữ khóa advisory `insight:<tên>` nên chỉ một bản chạy | `app/modules/insight/worker.py:17-41` |
| `nilm` | Mỗi `nilm_poll_s` đọc công tơ chính của từng nhà, chạy mô hình, ghi `tb_device_estimate`. Nhà lỗi bị lùi 60 giây, gấp đôi mỗi lần, tối đa 600 giây. Khóa advisory theo nhà nằm trong `runner.py` | `app/modules/nilm/worker.py`, `services/runner.py:26` |
| `db` | TimescaleDB 2.31 trên PostgreSQL 18, pgvector. Schema `public`, `ai`, `etl`, `copilot_ro` | `docker-compose.yml:17-44` |
| Keycloak | Realm `wattprint`, nạp từ `keycloak/realm/`, có Postgres riêng. Chi tiết: [keycloak.md](../auth/keycloak.md) | `docker-compose.yml:46-111` |
| `wattprint-agent` | Dịch vụ Text2SQL riêng: backend, frontend, worker, Postgres (metadata và bản đọc), Qdrant. Copilot và energy gọi `POST /api/v1/text2sql/chat/stream` và `/chat`; worker kéo số liệu qua `/internal/export` | agent `compose.yaml`, `compose.wattprint.yaml` |

## Tác vụ nền

Worker `insight` kiểm tra mỗi `insight_poll_s` (60 giây) tác vụ nào đến hạn.

| Tác vụ | Chu kỳ | Việc làm |
|---|---|---|
| `bills` | 1 giờ | Tính hóa đơn cho kỳ đã kết thúc và kỳ đang chạy |
| `expect_train` | 24 giờ | Huấn luyện mô hình mức dùng kỳ vọng của nhà và thiết bị |
| `expect` | 1 giờ | Tính kWh kỳ vọng theo giờ |
| `forecasts` | 24 giờ | Chụp dự báo hóa đơn cuối kỳ |
| `cohorts` | 24 giờ | Thống kê nhóm nhà tương tự |
| `alerts` | 5 phút | Chạy các bộ phát hiện bất thường |
| `watches` | 1 phút | Kiểm tra lệnh theo dõi của người dùng |
| `upkeep` | 1 giờ | Xóa token phạm vi, lệnh theo dõi, bản đọc và nhật ký gửi ra ngoài quá hạn |
| `cleanup` | 24 giờ | Xóa dữ liệu theo bậc thời hạn, chỉ khi `RETENTION_TIERS=true` |
| `nilm_lag` | 24 giờ | Phát sự kiện khi NILM chậm hơn công tơ 20 ngày; service notification báo Telegram cho người bảo trì |

Nguồn: `app/modules/insight/worker.py:29-41`, `app/modules/insight/services/jobs.py`.

## Wappi

![Một lượt chat Wappi: api kiểm tra đồng ý, hỏi LLM, lặp tối đa 4 lượt gọi công cụ, gọi Text2SQL khi dùng query_data, rồi stream SSE về web](../diagrams/wappi-copilot-sequence.svg)

*Hình 3. Một lượt chat Wappi, từ câu hỏi đến luồng SSE.*

Công cụ, chế độ an toàn và đồng ý: xem [README](../../README.md#trợ-lý-wappi). Giọng nói tạm dừng: hai tuyến `/copilot/voice/transcribe` và `/copilot/messages/{id}/speech` trả 503 `voice_unavailable`.

## Giới hạn đã biết

| Giới hạn | Nguồn |
|---|---|
| `TEXT2SQL_SERVICE_KEY` rỗng theo mặc định ở cả hai phía. Agent bỏ kiểm tra `X-Service-Key` khi khóa rỗng | `app/config.py`, `docker-compose.yml` |
| `CONSENT_ENFORCED` và `RETENTION_TIERS` mặc định `false`. Production bật hai cờ qua `.env` | `app/config.py` |
| Không có endpoint tạo nhà, gắn công tơ hay nhận số đo thật. Nhà demo tạo bằng `scripts/seed_demo_homes.py` | `app/modules/ops/routes/__init__.py` |

## Lịch sử

