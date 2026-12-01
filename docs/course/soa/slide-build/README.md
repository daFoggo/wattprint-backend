# Dựng slide bảo vệ SOA

Kết quả: `docs/course/soa/SOA-WattPrint-Slide.pptx` (10 slide, 16:9, có ghi chú người nói) và `.pdf`.

Cần: Node 22, Microsoft PowerPoint (xuất PDF). Chạy từng lệnh một, từ thư mục này. Đóng PowerPoint trước.

```text
npm install
node trim-figures.js                       # cắt lề PNG báo cáo (hiện chưa slide nào dùng ảnh; bỏ qua được)
node build-slides.js                       # ghi ../SOA-WattPrint-Slide.pptx
powershell -NoProfile -File export-pdf.ps1 # PowerPoint COM xuất ../SOA-WattPrint-Slide.pdf
```

Kiểm: `pdftoppm -png -r 80 ../SOA-WattPrint-Slide.pdf preview/s` rồi xem từng ảnh.

- Số liệu lấy từ `../report/*.md`, `../api/fault-results.md`, `../api/newman-run.txt`. Sửa số trong `build-slides.js`, không sửa PDF.
- Màu theo profile wattprint (đọc từ `report/figures/*.svg`). Phông Calibri và Consolas: Geist thiếu glyph tiếng Việt ổn định và có thể không có trên máy bảo vệ. Sơ đồ slide 3 và 6 vẽ bằng shape của PowerPoint (sửa được), không dùng ảnh.
- Ô `[Sinh viên 1]`, `[MSSV]`, `[Tên trường, khoa]`, `[Họ tên]` ở slide 1 cần điền tay.
- Nếu PowerPoint treo: tắt `POWERPNT.EXE` rồi chạy lại.
