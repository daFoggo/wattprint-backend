# Tài liệu SOA WattPrint

WattPrint phục vụ web và Android trên cùng API production. Backend chia thành năm service gồm `account`, `energy`, `copilot`, `notification` và `text2sql`. [Thiết kế hệ thống](../../system/architecture/target.md).

| Tệp | Nội dung |
|---|---|
| [requirement-map.md](requirement-map.md) | Đối chiếu từng yêu cầu với code (Có, Một phần, Chưa) |
| [demo-runbook.md](demo-runbook.md) | Lệnh demo, tắt một service, thời gian, câu hỏi bảo vệ |
| [api/](api/) | OpenAPI mỗi service, bộ Postman, kết quả đo lỗi |

Báo cáo nằm trong [report/](report/): [giới thiệu](report/ch01-gioi-thieu.md), [kiến trúc](report/ch02-kien-truc.md), [thiết kế API](report/ch03-thiet-ke-api.md), [giao tiếp giữa service](report/ch04-giao-tiep.md), [độ tin cậy](report/ch05-do-tin-cay.md), [triển khai và kiểm thử](report/ch06-trien-khai-kiem-thu.md), [đánh giá](report/ch07-danh-gia.md) và [kết luận](report/ch08-ket-luan.md). `report/build_docx.py` dựng tệp Word theo mẫu của trường, `report/logos.py` dựng hình và kiểm chữ tràn khung.
