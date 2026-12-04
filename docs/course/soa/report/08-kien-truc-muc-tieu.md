# Chương 8. Liên lạc giữa các service

Chương này mô tả cách bốn service backend và text2sql nói chuyện với nhau: lời gọi đồng bộ, sự kiện qua RabbitMQ và saga xóa tài khoản. Sơ đồ tổng thể và bảng sở hữu dữ liệu nằm ở chương 2 (Hình 2.1, Hình 2.3); thiết kế và lộ trình ở [target.md](../../../system/architecture/target.md).

## 8.1 Gọi đồng bộ

Mọi lời gọi giữa bốn service backend đi qua `ServiceClient` (`libs/wattprint_common/wattprint_common/http.py`) kèm `X-Service-Key` trên route `/internal/*`. Lời gọi tới text2sql, LLM và Keycloak không qua `ServiceClient` mà có timeout riêng. Quy tắc timeout, thử lại, breaker: mục 4.2 và 4.3.

| Từ | Tới | Để làm gì |
|---|---|---|
| Envoy | account | Quyền theo nhà cho mỗi yêu cầu có token |
| account | energy, copilot, notification | Xóa dữ liệu (saga), nhật ký gửi ra ngoài; hỏi energy hồ sơ nhà (nhà demo, mức chi tiết AI cho route copilot) |
| energy | account | Mức chi tiết và chủ nhà; lỗi thì coi như `daily` |
| copilot | energy | `POST /internal/tools/{name}` (15 công cụ) |
| notification | account, energy | Người nhận; nội dung thư tuần |
| copilot, energy | text2sql | Câu hỏi dữ liệu, kèm claim ký (nhà, mức chi tiết) |
| text2sql | energy | Kéo `/internal/export/{dataset}` vào bản đọc |

## 8.2 Sự kiện

![Account ghi thành viên và tb_outbox trong một giao dịch, RabbitMQ chuyển account.member.removed tới queue của energy và copilot, mỗi bên ghi tb_processed_message cùng giao dịch; quá 5 lần giao thì vào hàng chết](figures/event-flow.svg)

*Hình 8.1. Một sự kiện từ outbox tới hai consumer idempotent.*

Exchange `wattprint.events`. Bên phát ghi outbox cùng giao dịch với thay đổi; bên nhận ghi `tb_processed_message` cùng giao dịch với tác dụng. Queue quorum, quá 5 lần giao thì vào `<queue>.dlq` (`scripts/replay_dlq.py` phát lại).

| Sự kiện | Phát | Nhận |
|---|---|---|
| `account.member.changed`, `account.member.removed` | account | energy, copilot |
| `account.guest.expired` | account | energy, copilot, notification |
| `energy.alert.opened`, `energy.nilm.lagging` | energy | notification |
| `copilot.feedback.negative` | copilot | notification |

## 8.3 Saga xóa tài khoản

![Sáu trạng thái của saga từ REQUESTED đến DONE, nhánh COMPENSATED khi energy từ chối, chờ và thử lại khi lỗi](figures/deletion-saga.svg)

*Hình 8.2. Saga xóa tài khoản.*

| Trạng thái | Bước kế | Khi lỗi |
|---|---|---|
| `REQUESTED` (tài khoản bị khóa) | energy xóa | energy trả 4xx: `COMPENSATED`, mở lại tài khoản; không trả lời: chờ |
| `ENERGY_ERASED` | copilot xóa | chờ, gọi lại |
| `COPILOT_ERASED` | notification xóa | chờ, gọi lại |
| `NOTIFICATION_ERASED` | xóa user Keycloak | backoff 1 phút đến 1 giờ |
| `IDENTITY_DELETED` | xóa dòng người dùng, `DONE` | quét lại |

Xong trong 8 giây thì 204, chưa xong thì 202 kèm `saga_id`. Vòng quét chạy mỗi 60 giây. Sau `ENERGY_ERASED` chỉ đi tới, không hoàn tác (`services/account/account_service/services/account.py`).

## 8.4 Còn thiếu

| Việc | Chi tiết |
|---|---|
| Một lệnh cho cả hệ thống | Text2sql chạy bằng compose thứ hai |
| Web xử lý 202 khi xóa tài khoản | Web nhận 202, và phản hồi 409 `account_deleting` khi bấm xóa lần hai có thông báo riêng (test `delete-account.test.ts` ở repo web) |
| Một khóa text2sql cho hai việc | Xác thực API và ký claim dùng chung `TEXT2SQL_SERVICE_KEY`; việc kéo export đã có khóa riêng `TEXT2SQL_EXPORT_KEY` |
| Phân quyền database | Mỗi service chạy bằng role `*_app` chỉ đọc ghi dòng; migration chạy bằng role chủ sở hữu và tạo role này (`libs/wattprint_common/wattprint_common/db_roles.py`, test `services/notification/tests/test_migrations.py`). `deploy/backup.sh` dump cả năm database. Bản cũ của bảng còn trong `db` |
| Newman trong CI, log tập trung | Chưa có |
