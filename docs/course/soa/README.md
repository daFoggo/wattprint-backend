# Tài liệu SOA WattPrint

WattPrint phục vụ web và Android trên cùng API production. Backend chia thành năm service gồm `account`, `energy`, `copilot`, `notification` và `text2sql`. [Thiết kế hệ thống](../../system/architecture/target.md).

| Tệp | Nội dung |
|---|---|
| [requirement-map.md](requirement-map.md) | Đối chiếu từng yêu cầu với code (Có, Một phần, Chưa) |
| [demo-runbook.md](demo-runbook.md) | Lệnh demo, tắt một service, thời gian, câu hỏi bảo vệ |
| [api/](api/) | OpenAPI mỗi service, bộ Postman, kết quả đo lỗi |

Báo cáo trình bày [bài toán](report/ch02-bai-toan.md), [kiến trúc](report/ch03-kien-truc.md), [gateway](report/ch04-api-gateway.md), [giao tiếp](report/ch05-giao-tiep.md), [độ tin cậy](report/ch06-do-tin-cay.md), [triển khai và kiểm thử](report/ch07-trien-khai-kiem-thu.md) và [đánh giá](report/ch08-danh-gia.md). [Phụ lục](report/phu-luc.md) liệt kê các collection Postman và tệp OpenAPI.
