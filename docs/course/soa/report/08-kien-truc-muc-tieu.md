# Chương 8. Kiến trúc năm service

Chương này mô tả backend sau khi tách (mốc M0 đến M6 của [target.md](../../../architecture/target.md)). Chương 1 đến 6 viết trước khi tách.

## 8.1 Tổng quan

![Web và app gọi Envoy; Envoy kiểm JWT, hỏi account về quyền rồi định tuyến tới account, energy, copilot, notification; copilot gọi energy và text2sql; RabbitMQ chở sự kiện; mỗi service có database riêng](figures/target-architecture.svg)

*Hình 8.1. Năm service sau một gateway. Nguồn: [target-architecture.html](figures/target-architecture.html).*

| Service | Sở hữu | Database | Vì sao tách |
|---|---|---|---|
| account | Người dùng, đồng ý, thành viên, lời mời, khách demo, saga xóa | `account-db` | Dữ liệu định danh; gateway hỏi quyền ở một chỗ |
| energy (`services/core`: api, insight, nilm, replay) | Nhà, công tơ, số đo, hóa đơn, dự báo, NILM, cảnh báo, công cụ dữ liệu | `db` (TimescaleDB) | NILM ghi ước tính và checkpoint trong một giao dịch, tách ra là giao dịch phân tán |
| copilot | Chat, LLM, bộ lọc, hội thoại, tài liệu | `copilot-db` (pgvector) | Bảng riêng, phụ thuộc LLM ngoài, lỗi không được kéo theo số liệu |
| notification | Tùy chọn, hàng gửi, thư, Telegram | `notification-db` | SMTP chậm và lỗi không được giữ giao dịch của energy |
| text2sql (`wattprint-agent`) | Sinh và chạy SQL cho câu hỏi tự do | Postgres, Qdrant riêng | Dịch vụ độc lập, đọc bản sao chứ không chạm database của WattPrint |

## 8.2 Gọi đồng bộ

Mọi lời gọi giữa bốn service backend đi qua `ServiceClient` (`libs/wattprint_common/wattprint_common/http.py`) kèm `X-Service-Key` trên route `/internal/*`. Quy tắc timeout, thử lại, breaker: [requirement-map.md](../requirement-map.md), bảng "Độ tin cậy".

| Từ | Tới | Để làm gì |
|---|---|---|
| Envoy | account | Quyền theo nhà cho mỗi yêu cầu có token |
| account | energy, copilot, notification | Xóa dữ liệu (saga), nhật ký gửi ra ngoài; hỏi energy hồ sơ nhà (nhà demo, mức chi tiết AI cho route copilot) |
| energy | account | Mức chi tiết và chủ nhà; lỗi thì coi như `daily` |
| copilot | energy | `POST /internal/tools/{name}` (15 công cụ) |
| notification | account, energy | Người nhận; nội dung thư tuần |
| copilot, energy | text2sql | Câu hỏi dữ liệu, kèm claim ký (nhà, mức chi tiết) |
| text2sql | energy | Kéo `/internal/export/{dataset}` vào bản đọc |

## 8.3 Sự kiện

Exchange `wattprint.events`. Bên phát ghi outbox cùng giao dịch với thay đổi; bên nhận ghi `tb_processed_message` cùng giao dịch với tác dụng. Queue quorum, quá 5 lần giao thì vào `<queue>.dlq` (`scripts/replay_dlq.py` phát lại).

| Sự kiện | Phát | Nhận |
|---|---|---|
| `account.member.changed`, `account.member.removed` | account | energy, copilot |
| `account.guest.expired` | account | energy, copilot, notification |
| `energy.alert.opened`, `energy.nilm.lagging` | energy | notification |
| `copilot.feedback.negative` | copilot | notification |

## 8.4 Saga xóa tài khoản

| Trạng thái | Bước kế | Khi lỗi |
|---|---|---|
| `REQUESTED` (tài khoản bị khóa) | energy xóa | energy trả 4xx: `COMPENSATED`, mở lại tài khoản; không trả lời: chờ |
| `ENERGY_ERASED` | copilot xóa | chờ, gọi lại |
| `COPILOT_ERASED` | notification xóa | chờ, gọi lại |
| `NOTIFICATION_ERASED` | xóa user Keycloak | backoff 1 phút đến 1 giờ |
| `IDENTITY_DELETED` | xóa dòng người dùng, `DONE` | quét lại |

Xong trong 8 giây thì 204, chưa xong thì 202 kèm `saga_id`. Vòng quét chạy mỗi 60 giây. Sau `ENERGY_ERASED` chỉ đi tới, không hoàn tác (`services/account/account_service/services/account.py`).

## 8.5 Còn thiếu

| Việc | Chi tiết |
|---|---|
| Một lệnh cho cả hệ thống | Text2sql chạy bằng compose thứ hai |
| Web xử lý 202 khi xóa tài khoản | Ghi trong [debt.md](../../../debt.md); chưa kiểm lại ở repo web |
| Một khóa text2sql cho ba việc | Xác thực API, ký claim, mở export |
| Phân quyền database | account-db, copilot-db một role; bản cũ của bảng còn trong `db`; chưa có lịch backup cho hai database mới |
| Newman trong CI, log tập trung | Chưa có |
