# Slide bảo vệ SOA

`slide-soa-wattprint.pptx`: 12 slide (bìa, mười slide nội dung, cảm ơn), kể theo một mạch từ bài toán tới demo. Kịch bản, phân vai và bảng đối chiếu với đề: `docs/work/2026-12-20-soa-slides-v2/kich-ban.md`. Ghi chú người nói nằm trong phần notes. Số liệu lấy từ `../report` và `../api`.

Dựng lại (cần repo `wattprint-nextjs` cạnh repo này, vì bộ vẽ `lib.py`, `ds.py` nằm ở đó):

```powershell
uv run soa.py
..\..\..\..\..\wattprint-nextjs\docs\course\slides\embed-fonts.ps1 (Resolve-Path slide-soa-wattprint.pptx)
```

`img/` chép từ ảnh chụp web và Expo; `img/frames/` là khung thiết bị do `frames.py` của bộ slide dựng.
