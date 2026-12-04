# Báo cáo SOA: cách dựng lại DOCX và PDF

Nguồn: các chương `00-front.md` đến `99-phu-luc.md` và `figures/*.svg`. Kết quả:
`docs/course/soa/BaoCao-SOA-WattPrint.docx` và `docs/course/soa/BaoCao-SOA-WattPrint.pdf`.

`build_report.py` đọc mẫu `docs/course/soa/template/ref_style.docx`. Mẫu này không còn trong repo, nên muốn dựng phải trỏ `TEMPLATE` tới một file mẫu khác.

Cần: Python 3 (chỉ thư viện chuẩn), Chrome hoặc Edge (vẽ SVG thành PNG), Microsoft Word (cập nhật mục lục, xuất PDF).
Đóng Word trước khi chạy. Chạy **từng lệnh một, từng tiến trình riêng** từ thư mục `docs/course/soa/report/build`:

```text
python build_report.py
powershell -NoProfile -File update-fields.ps1
powershell -NoProfile -File export-pdf.ps1
```

| Bước | Việc làm |
|---|---|
| `build_report.py` | Đọc markdown, vẽ SVG thành PNG rộng 2400 px (`build/png/`), ghi DOCX từ `../../template/ref_style.docx` (kiểu chữ, chân trang, khung bìa) |
| `update-fields.ps1` | Word cập nhật mục lục, danh mục hình, danh mục bảng (hai lượt) rồi lưu DOCX |
| `export-pdf.ps1` | Word xuất PDF (nhúng phông). Đếm trang bằng `pdfinfo` |

Quy ước dựng: tiêu đề `# Chương n.` thành `CHƯƠNG n.` in hoa; mỗi bảng được đánh số `Bảng n.k` (phụ lục: `Bảng A.k`)
với tên lấy từ tiêu đề mục; hình lấy số từ dòng chú thích in nghiêng trong markdown. Các ô `[...]` ở `00-front.md`
thành trường `[Điền: ...]` tô vàng. Mỗi hình nằm trên một trang ngang riêng. `figures/make_figures.py` sinh ba hình (`deployment`, `service-data`, `deletion-saga`); các hình còn lại sửa tay ở `.svg` và `.html`.

Lưu ý vận hành, đã gặp ngày 02/12/2026: gộp ba lệnh vào một script PowerShell, hoặc gọi Word từ PowerShell lồng nhau,
làm Word treo (PowerShell chạy 100% CPU, không kết thúc). Vì vậy giữ ba lệnh riêng, và `export-pdf.ps1` chỉ gọi
`ExportAsFixedFormat` với hai tham số. Nếu bị treo, tắt `WINWORD.exe` rồi chạy lại.
