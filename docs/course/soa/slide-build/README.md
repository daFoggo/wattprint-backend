# Dựng slide bảo vệ SOA

Kết quả: `docs/course/soa/SOA-WattPrint-Slide.pptx` (10 slide, 16:9, 1920x1080 px) và `.pdf`. Dựng bằng python-pptx; phông Geist nhúng vào pptx.

Cần: Python 3.12+ với `uv`, Microsoft PowerPoint (xuất PDF), `pdftoppm` (xem thử). Chạy từng lệnh một, từ thư mục này. Đóng PowerPoint và Word trước.

```text
# 1. Hình: sinh HTML, rồi PNG @2 bằng skill diagram-design (cần playwright và Chromium)
uv run --no-project python make_figures.py        # ghi figures/slide-*.html
uv run --no-project --with playwright python <skill>/scripts/export_png.py figures/slide-current.html figures/slide-current.png 2
#   (lặp cho slide-target, slide-gateway, slide-saga)
# 2. Deck
uv run --no-project --with python-pptx --with pillow --with lxml python build_slides.py ../SOA-WattPrint-Slide.pptx
uv run --no-project --with python-pptx --with pillow --with lxml python embed_fonts.py ../SOA-WattPrint-Slide.pptx
# 3. PDF qua PowerPoint COM
powershell -NoProfile -ExecutionPolicy Bypass -File export_pdf.ps1 -in <đường dẫn tuyệt đối tới pptx> -pdf <đường dẫn tuyệt đối tới pdf>
```

Kiểm: `pdftoppm -png -r 60 ../SOA-WattPrint-Slide.pdf s` rồi xem từng ảnh (tràn chữ, bị cắt). `<skill>` là `~/.agents/skills-library/diagram-design`.

| Tệp | Việc |
|---|---|
| `build_slides.py` | Nội dung và bố cục 10 slide (hàm `rect`, `text`, `chip`, `panel`, `img`) |
| `embed_fonts.py` | Nhúng Geist và Geist Mono (TTF đầy đủ) vào pptx |
| `export_pdf.ps1` | PowerPoint COM xuất PDF |
| `figures/make_figures.py` | Sinh 4 sơ đồ HTML, preset slide-16x9 (1280x720, bảng cỡ chữ presentation), profile wattprint |
| `figures/slide-*.html` | Nguồn của hình; `slide-*.png` là bản xuất đưa vào slide |
| `assets/` | Logo PTIT và phông Geist (OFL) |

- Số liệu lấy từ `../report/*.md`, `../api/fault-results.md`, `../api/newman-run.txt`, `../requirement-map.md`. Sửa trong `build_slides.py`, không sửa PDF.
- Mỗi slide ghi rõ "ĐANG CHẠY" (backend, worker, agent) hoặc "ĐỀ XUẤT" (bản ba service cũ; thiết kế hiện hành là năm service ở `docs/architecture/target.md`).
- Sơ đồ: `python <skill>/scripts/self_check.py` và `verify_geometry.py` cho từng HTML phải sạch.
- Ô `[Điền: ...]` ở slide 1 (nhóm, lớp, giảng viên, họ tên, MSSV) cần điền tay: `requirement-soa.docx` không ghi nhóm, lớp hay giảng viên.
- Nếu PowerPoint treo: tắt `POWERPNT.EXE` rồi chạy lại.
