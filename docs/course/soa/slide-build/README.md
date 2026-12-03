# Dựng slide bảo vệ SOA

Kết quả: `docs/course/soa/SOA-WattPrint-Slide.pptx` (10 slide, 16:9, 1920x1080 px) và `.pdf`. Dựng bằng python-pptx; phông Geist nhúng vào pptx.

Cần: Python 3.12+ có `python-pptx`, `pillow`, `lxml` (hoặc `uv run --no-project --with python-pptx --with pillow --with lxml`), Chrome hoặc Edge, Microsoft PowerPoint (xuất PDF), `pdftoppm` (xem thử). Chạy từng lệnh một, từ thư mục này. Đóng PowerPoint và Word trước.

```text
# 1. Hình: sinh SVG và PNG @2 bằng Chrome hoặc Edge (phông Geist lấy từ assets/fonts)
python figures/make_figures.py
# 2. Deck
python build_slides.py ../SOA-WattPrint-Slide.pptx
python embed_fonts.py ../SOA-WattPrint-Slide.pptx
# 3. PDF qua PowerPoint COM
powershell -NoProfile -ExecutionPolicy Bypass -File export_pdf.ps1 -in <đường dẫn tuyệt đối tới pptx> -pdf <đường dẫn tuyệt đối tới pdf>
```

Kiểm: `pdftoppm -png -r 60 ../SOA-WattPrint-Slide.pdf s` rồi xem từng ảnh (tràn chữ, bị cắt).

| Tệp | Việc |
|---|---|
| `build_slides.py` | Nội dung và bố cục 10 slide (hàm `rect`, `text`, `chip`, `panel`, `img`) |
| `embed_fonts.py` | Nhúng Geist và Geist Mono (TTF đầy đủ) vào pptx |
| `export_pdf.ps1` | PowerPoint COM xuất PDF |
| `figures/make_figures.py`, `fig_lib.py` | Vẽ 3 sơ đồ slide (kiến trúc, gateway, saga) thành `slide-*.svg` rồi `slide-*.png` |
| `assets/` | Logo PTIT và phông Geist (OFL) |

- Số liệu lấy từ `../report/*.md`, `../api/fault-results.md`, `../api/newman-run.txt`, `../requirement-map.md`. Sửa trong `build_slides.py`, không sửa PDF.
- Mọi slide mô tả hệ thống năm service đang chạy (`docs/architecture/target.md`); không còn phần "đề xuất".
- Ô `[Điền: ...]` ở slide 1 (nhóm, lớp, giảng viên, họ tên, MSSV) cần điền tay: `requirement-soa.docx` không ghi nhóm, lớp hay giảng viên.
- Nếu PowerPoint treo: tắt `POWERPNT.EXE` rồi chạy lại.
