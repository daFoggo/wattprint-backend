"""Ghép ảnh màn hình Android thành hình cho báo cáo: uv run --with pillow python montage.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

SRC = Path(__file__).resolve().parents[5] / "wattprint-expo/docs/screenshots/mobile"
OUT = Path(__file__).parent / "img"
FONT = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 30)
FIGS = {
    "app-tong-quan.png": [("01-home", "Hôm nay"), ("02-stats", "Thống kê"), ("12-devices", "Thiết bị"), ("13-device-detail", "Chi tiết thiết bị")],
    "app-hoa-don.png": [("07-billing", "Tiền điện và bậc giá"), ("10-plan-pick", "Kế hoạch tránh bậc"), ("18-notification-settings", "Thông báo đẩy"), ("25-wappi-answer", "Hỏi Wappi")],
}
W, H, GAP, LABEL = 432, 960, 36, 64

for name, shots in FIGS.items():
    sheet = Image.new("RGB", (len(shots) * W + (len(shots) - 1) * GAP, H + LABEL), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (file, label) in enumerate(shots):
        im = Image.open(SRC / f"{file}.jpg").convert("RGB").resize((W, H), Image.LANCZOS)
        x = i * (W + GAP)
        sheet.paste(im, (x, 0))
        draw.rectangle([x, 0, x + W - 1, H - 1], outline="#d0d0d0", width=2)
        draw.text((x + W / 2, H + LABEL / 2), label, font=FONT, fill="#222", anchor="mm")
    sheet.save(OUT / name, optimize=True)
    print(name, sheet.size, (OUT / name).stat().st_size // 1024, "KB")
