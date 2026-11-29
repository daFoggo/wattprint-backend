# Tài liệu SOA WattPrint

Bản đối chiếu ngày 30/11/2026 mô tả WattPrint hiện tại theo mã nguồn và cấu hình. [Kiến trúc hiện tại](../architecture/README.md) là điểm tra cứu các ranh giới triển khai, luồng chính và liên kết tới bằng chứng. [Thiết kế database](../database-design.md) giải thích kho nghiệp vụ, tổng hợp và các phần đề xuất tách dữ liệu.

| Bản bàn giao | Tệp |
|---|---|
| Báo cáo | [Word](BaoCao-SOA-WattPrint.docx) và [PDF](BaoCao-SOA-WattPrint.pdf) |
| Slide | [PowerPoint](SOA-WattPrint-Slide.pptx) và [PDF](SOA-WattPrint-Slide.pdf) |
| Thuật ngữ | [Từ điển](TU-DIEN-THUAT-NGU.md) |

Phương án môn học dùng Envoy, RabbitMQ, các kho nghiệp vụ tách riêng và saga. Báo cáo hiện tại giữ phương án này để đối chiếu với một FastAPI theo mô-đun, các worker dùng chung TimescaleDB và Text2SQL độc lập. Các [sơ đồ Excalidraw](../architecture/) và [nguồn SOA tại mốc 5ae67bf](https://github.com/daFoggo/wattprint-backend/tree/5ae67bf/docs/soa) lưu phương án lịch sử.

## Dựng lại

- Báo cáo lấy nội dung từ [draft/content.py](draft/content.py) và dùng [hướng dẫn dựng báo cáo](draft/README.md).
- Slide dựng bằng [slide/build_slides.py](slide/build_slides.py) và xuất PDF qua [slide/export_pdf.ps1](slide/export_pdf.ps1).

Chạy các lệnh sau từ `docs/soa` để dựng lại slide và hình triển khai của báo cáo. Cần `python-pptx`, Pillow, PowerPoint và Poppler.

```powershell
python slide/build_slides.py SOA-WattPrint-Slide.pptx
python slide/embed_fonts.py SOA-WattPrint-Slide.pptx
powershell -NoProfile -File slide/export_pdf.ps1 (Join-Path $PWD 'SOA-WattPrint-Slide.pptx') (Join-Path $PWD 'SOA-WattPrint-Slide.pdf')
pdftoppm -f 2 -l 2 -r 96 -x 56 -y 266 -W 1814 -H 680 -png -singlefile SOA-WattPrint-Slide.pdf draft/figures/as-built-topology
```
