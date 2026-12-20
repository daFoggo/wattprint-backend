# Slide bảo vệ SOA

`slide-soa-wattprint.pptx`: 10 slide (đề giới hạn 10), mỗi slide ghi yêu cầu của đề trên dòng nhỏ đầu trang. Ghi chú người nói nằm trong phần notes. Số liệu lấy từ `../report`.

Dựng lại (cần repo `wattprint-nextjs` cạnh repo này, vì bộ vẽ `lib.py`, `ds.py` nằm ở đó):

```powershell
uv run soa.py
..\..\..\..\..\wattprint-nextjs\docs\course\slides\embed-fonts.ps1 (Resolve-Path slide-soa-wattprint.pptx)
```

`img/` chép từ ảnh chụp web và Expo; `img/frames/` là khung thiết bị do `frames.py` của bộ slide dựng.
