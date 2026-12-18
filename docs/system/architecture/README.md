# Kiến trúc WattPrint

Kiến trúc đang chạy của backend WattPrint, đối chiếu với `docker-compose.yml`, `envoy/envoy.yaml` và mã ngày 18/12/2026.

Năm service: account, energy (`services/core`: `api`, `insight`, `nilm`, `replay`), copilot, notification, và text2sql (`services/text2sql`: `text2sql`, `text2sql-worker`, `text2sql-db`, `qdrant`). Envoy là cổng vào của 84 thao tác nghiệp vụ từ web và Android. RabbitMQ chở sự kiện, mỗi service sở hữu cơ sở dữ liệu riêng. Lý do chia và lộ trình: [target.md](target.md). Gateway, sự kiện, saga: mục 6, 5 và 7 của [target.md](target.md).

## Sơ đồ

![Web và app gọi Envoy; Envoy kiểm JWT, hỏi account về quyền rồi định tuyến tới account, energy, copilot, notification; copilot gọi energy và text2sql; RabbitMQ chở sự kiện; mỗi service có database riêng](../diagrams/target-architecture.svg)

*Hình 1. Năm service sau một gateway.*

| Khối | Việc làm | Nguồn |
|---|---|---|
| `envoy` | Kiểm JWT, `ext_authz` gọi account, định tuyến, timeout, trần tải | `envoy/envoy.yaml` |
| `account` | Người dùng, đồng ý, thành viên, khách demo, saga xóa tài khoản. `account-db` | `services/account` |
| `api` | Energy: nhà, `/energy`, `/expected`, `/billing`, `/insights`, SSE `/energy/stream`, `/internal/tools`, `/internal/export`. Chạy `alembic upgrade head` trước uvicorn | `services/core/app/main.py` |
| `replay` | Phát CSV REFIT của nhà demo vào `tb_reading` mỗi 5 giây | `services/core/scripts/replay_refit.py` |
| `insight` | Các tác vụ ở bảng dưới, mỗi tác vụ một khóa advisory | `services/core/app/modules/insight/worker.py` |
| `nilm` | Chạy mô hình trên công tơ chính, ghi `tb_device_estimate`. Nhà lỗi lùi 60 giây, gấp đôi, tối đa 600 giây | `services/core/app/modules/nilm/worker.py` |
| `copilot` | Wappi: vòng lặp LLM, hội thoại, tài liệu; số liệu từ energy. `copilot-db` | `services/copilot` |
| `notification` | Tùy chọn, mã thiết bị, hàng gửi, thư cảnh báo, thư tuần, đẩy FCM HTTP v1, Telegram. `notification-db` | `services/notification` |
| `db` | TimescaleDB của energy | `docker-compose.yml` |
| `rabbitmq` | Exchange `wattprint.events` | `libs/wattprint_common/wattprint_common/events.py` |
| Keycloak | Keycloak 26.4.7 chạy realm `wattprint` với Postgres riêng. `account` dùng Keycloak Admin API cho cài đặt tài khoản trên web và Android. Chi tiết: [keycloak.md](../auth/keycloak.md) | `keycloak/realm/` |
| `text2sql` | Hỏi đáp SQL trên bản đọc riêng; `text2sql-worker` kéo số liệu qua `/internal/export` và index vào `qdrant`. `text2sql-db`. Chi tiết: [README](../../../services/text2sql/README.md) | `services/text2sql` |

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
| `upkeep` | 1 giờ | Xóa token phạm vi, lệnh theo dõi và nhật ký gửi ra ngoài quá hạn (copilot tự dọn dữ liệu của nó) |
| `cleanup` | 24 giờ | Xóa dữ liệu theo bậc thời hạn, chỉ khi `RETENTION_TIERS=true` |
| `nilm_lag` | 24 giờ | Phát sự kiện khi NILM chậm hơn công tơ 20 ngày; service notification báo Telegram cho người bảo trì |
| `plan_checkins` | 1 giờ | Phát `energy.plan.checkin` trong khung 08:00 giờ nhà cho kế hoạch tiết kiệm đang chạy từ nửa kỳ tới ngày cuối |

Nguồn: `services/core/app/modules/insight/worker.py`, `services/core/app/modules/insight/services/jobs.py`.

Giai đoạn vắng nhà không có job riêng và không có bảng: core tính từ `reading_1h` khi cần ([quy tắc 03-NV-15](../../business/03-nang-luong-thiet-bi/README.md)). `GET /energy/away` trả cho client, `compare_periods` và `explain_usage` trả trường `away` cho Wappi. `expect_train`, `expect` và `alerts` bỏ giai đoạn vắng khỏi mức thường lệ. Job `expect` còn gắn `away` vào các ngày đã chốt của kế hoạch tiết kiệm (`PlanDay.away`); ngày đó không tính vào tiến độ.

## Wappi

Copilot nhận `/copilot/chat` (SSE), gọi tối đa 4 lượt công cụ rồi trả lời. Công cụ, chế độ an toàn và đồng ý nằm ở [README](../../../README.md#trợ-lý-wappi). Giọng nói chạy qua OpenRouter (STT `microsoft/mai-transcribe-2.5`, TTS `microsoft/mai-voice-2.1-flash`, dự phòng `elevenlabs/eleven-flash-v2.5`) với các route `/copilot/voice/transcribe`, `/copilot/voice/speak`, `/copilot/voice/classify-reply` và `/copilot/messages/{id}/speech`, chung đồng ý `wappi` và trả 503 `voice_unavailable` khi thiếu khóa.

Hành động trong app của Wappi (`capabilities: ["actions_v1"]`) tách bước đề xuất khỏi bước thực thi: mô hình chỉ gọi dry-run và phát `action_proposal`, server lưu đề xuất trong `ai.ai_action` và chỉ thực thi khi người dùng gọi `POST /copilot/actions/{id}/confirm`. Client theo dõi hành động đang chạy qua SSE `GET /copilot/actions/{id}/events` (`action_result`), và khi watch tiền điện nổ, `proactive.py` tạo hội thoại có thẻ hệ thống rồi phát `copilot.proposal.ready`. Kiến trúc, sơ đồ trình tự, máy trạng thái và các quyết định thiết kế nằm ở [wappi-actions.md](wappi-actions.md).

## Giới hạn đã biết

| Giới hạn | Nguồn |
|---|---|
| `RETENTION_TIERS` mặc định `false`; `CONSENT_ENFORCED` mặc định `true` trong compose, `false` trong `config.py` | `docker-compose.yml`, `services/core/app/config.py` |
| Account chết thì mọi route đăng nhập trả 503 | [fault-results.md](../../course/soa/api/fault-results.md) |
| Không có endpoint tạo nhà, gắn công tơ hay nhận số đo thật; nhà demo tạo bằng script | `services/core/scripts/seed_demo_homes.py` |
