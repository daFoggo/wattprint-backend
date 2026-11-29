# Dựng báo cáo SOA WattPrint

`content.py` là nguồn chữ, bảng và trích dẫn. `figures/as-built-topology.png` là sơ đồ triển khai trong báo cáo. Dựng lại hình từ slide số 2 theo [hướng dẫn SOA](../README.md#dựng-lại).

Chạy từ thư mục này với `python-docx`, Pillow và Microsoft Word.

```powershell
$raw = Join-Path ([IO.Path]::GetTempPath()) ('wattprint-soa-' + [guid]::NewGuid().ToString('N') + '.docx')
python build_report.py nguon/ref_style.docx nguon/template.docx $raw
powershell -NoProfile -File update_fields.ps1 -in $raw -out (Join-Path $PWD '../BaoCao-SOA-WattPrint.docx') -pdf (Join-Path $PWD '../BaoCao-SOA-WattPrint.pdf')
```

Kiểm tra mục lục sau khi xuất PDF. Báo cáo đối chiếu kiến trúc, không thay cho bộ số liệu diễn tập lỗi của học phần.
