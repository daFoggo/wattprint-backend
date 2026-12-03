# Tài liệu SOA WattPrint

Báo cáo và slide môn SOA, viết từ hệ thống năm service đang chạy (account, energy, copilot, notification, text2sql), đối chiếu với code ngày 04/12/2026. Thiết kế: [architecture/target.md](../../architecture/target.md). Tất cả chương, slide, DOCX và PDF đã cập nhật theo hệ thống này.

| Tệp | Nội dung |
|---|---|
| [requirement-map.md](requirement-map.md) | Đối chiếu từng yêu cầu với code (Có, Một phần, Chưa) |
| [api/](api/) | OpenAPI mỗi service, bộ Postman, kết quả đo lỗi |
| [report/](report/) | Nguồn báo cáo (markdown), hình trong `report/figures/` |
| [template/](template/) | Mẫu Word của báo cáo |
| [slide-build/](slide-build/) | Nguồn dựng slide bảo vệ: `build_slides.py` (python-pptx), sơ đồ, `export_pdf.ps1`. Lệnh dựng ở [slide-build/README.md](slide-build/README.md) |
| [SOA-WattPrint-Slide.pptx](SOA-WattPrint-Slide.pptx), [.pdf](SOA-WattPrint-Slide.pdf) | Slide bảo vệ, 10 trang |

Kiến trúc hiện tại: [docs/architecture/README.md](../../architecture/README.md). Các phiên bản cũ của báo cáo nằm trong lịch sử git (mốc `8aec32d`).
